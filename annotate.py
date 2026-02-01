"""
SublimeAnnotate - A plugin for attaching sticky notes/comments to text regions.
"""

import sublime
import sublime_plugin
import json
import os
import uuid
from datetime import datetime
from typing import Dict, List, Optional, Tuple


class AnnotationDatabase:
    """Manages persistent storage of annotations in JSON format."""
    
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if self._initialized:
            return
        
        self._initialized = True
        self._data: Dict[str, List[dict]] = {}
        self._db_path = None
        self._load_database()
    
    @property
    def db_path(self) -> str:
        """Get the path to the database file."""
        if self._db_path is None:
            user_dir = sublime.packages_path()
            annotate_dir = os.path.join(user_dir, "User", "SublimeAnnotate")
            os.makedirs(annotate_dir, exist_ok=True)
            self._db_path = os.path.join(annotate_dir, "database.json")
        return self._db_path
    
    def _load_database(self):
        """Load the database from disk."""
        if os.path.exists(self.db_path):
            try:
                with open(self.db_path, 'r', encoding='utf-8') as f:
                    self._data = json.load(f)
            except (json.JSONDecodeError, IOError) as e:
                print(f"SublimeAnnotate: Error loading database: {e}")
                self._data = {}
        else:
            self._data = {}
    
    def _save_database(self):
        """Save the database to disk."""
        try:
            with open(self.db_path, 'w', encoding='utf-8') as f:
                json.dump(self._data, f, indent=2, ensure_ascii=False)
        except IOError as e:
            print(f"SublimeAnnotate: Error saving database: {e}")
    
    def get_annotations(self, file_path: str) -> List[dict]:
        """Get all annotations for a specific file."""
        return self._data.get(file_path, [])
    
    def save_annotations(self, file_path: str, annotations: List[dict]):
        """Save annotations for a specific file."""
        if annotations:
            self._data[file_path] = annotations
        else:
            if file_path in self._data:
                del self._data[file_path]
        self._save_database()
    
    def add_annotation(self, file_path: str, annotation: dict):
        """Add a single annotation to a file."""
        if file_path not in self._data:
            self._data[file_path] = []
        self._data[file_path].append(annotation)
        self._save_database()
    
    def update_annotation(self, file_path: str, annotation_id: str, updates: dict):
        """Update an existing annotation."""
        if file_path in self._data:
            for ann in self._data[file_path]:
                if ann.get('id') == annotation_id:
                    ann.update(updates)
                    self._save_database()
                    return True
        return False
    
    def delete_annotation(self, file_path: str, annotation_id: str) -> bool:
        """Delete an annotation by ID."""
        if file_path in self._data:
            original_count = len(self._data[file_path])
            self._data[file_path] = [
                ann for ann in self._data[file_path] 
                if ann.get('id') != annotation_id
            ]
            if len(self._data[file_path]) != original_count:
                if not self._data[file_path]:
                    del self._data[file_path]
                self._save_database()
                return True
        return False


# Global database instance
db = AnnotationDatabase()


class AnnotationManager:
    """Manages annotations for a specific view."""
    
    REGION_KEY_PREFIX = "sublime_annotate_"
    
    def __init__(self, view: sublime.View):
        self.view = view
        self.file_path = view.file_name()
    
    def load_annotations(self):
        """Load and display all annotations for this view."""
        if not self.file_path:
            return
        
        # Clear existing regions
        self.clear_all_regions()
        
        # Load from database
        annotations = db.get_annotations(self.file_path)
        
        for annotation in annotations:
            self._display_annotation(annotation)
    
    def _display_annotation(self, annotation: dict):
        """Display a single annotation in the view."""
        region_start = annotation.get('region_start', 0)
        region_end = annotation.get('region_end', 0)
        annotation_id = annotation.get('id', '')
        
        if region_start == region_end:
            return
        
        region = sublime.Region(region_start, region_end)
        key = f"{self.REGION_KEY_PREFIX}{annotation_id}"
        
        # Get settings for styling
        settings = sublime.load_settings("SublimeAnnotate.sublime-settings")
        scope = settings.get("annotation_scope", "region.yellow")
        icon = settings.get("annotation_icon", "annotation")
        
        # Add the region with persistence flag
        self.view.add_regions(
            key,
            [region],
            scope,
            icon,
            sublime.DRAW_SOLID_UNDERLINE | sublime.DRAW_NO_FILL | sublime.PERSISTENT
        )
    
    def create_annotation(self, region: sublime.Region, content: str) -> dict:
        """Create a new annotation."""
        annotation = {
            'id': str(uuid.uuid4()),
            'region_start': region.begin(),
            'region_end': region.end(),
            'content': content,
            'timestamp': datetime.now().isoformat()
        }
        
        # Save to database
        db.add_annotation(self.file_path, annotation)
        
        # Display in view
        self._display_annotation(annotation)
        
        return annotation
    
    def update_annotation(self, annotation_id: str, content: str) -> bool:
        """Update an annotation's content."""
        success = db.update_annotation(
            self.file_path, 
            annotation_id, 
            {'content': content, 'timestamp': datetime.now().isoformat()}
        )
        return success
    
    def delete_annotation(self, annotation_id: str) -> bool:
        """Delete an annotation."""
        success = db.delete_annotation(self.file_path, annotation_id)
        if success:
            key = f"{self.REGION_KEY_PREFIX}{annotation_id}"
            self.view.erase_regions(key)
        return success
    
    def sync_annotations(self):
        """Sync current annotation regions back to database."""
        if not self.file_path:
            return
        
        annotations = db.get_annotations(self.file_path)
        updated_annotations = []
        
        for annotation in annotations:
            annotation_id = annotation.get('id', '')
            key = f"{self.REGION_KEY_PREFIX}{annotation_id}"
            regions = self.view.get_regions(key)
            
            if regions:
                # Update coordinates
                region = regions[0]
                annotation['region_start'] = region.begin()
                annotation['region_end'] = region.end()
                updated_annotations.append(annotation)
            # If no regions found, annotation was deleted (orphan cleanup)
        
        db.save_annotations(self.file_path, updated_annotations)
    
    def clear_all_regions(self):
        """Clear all annotation regions from the view."""
        for key in self.view.settings().get('regions', {}):
            if key.startswith(self.REGION_KEY_PREFIX):
                self.view.erase_regions(key)
    
    def get_annotation_at_point(self, point: int) -> Optional[Tuple[str, sublime.Region]]:
        """Get annotation ID and region at a specific point."""
        annotations = db.get_annotations(self.file_path)
        
        for annotation in annotations:
            annotation_id = annotation.get('id', '')
            key = f"{self.REGION_KEY_PREFIX}{annotation_id}"
            regions = self.view.get_regions(key)
            
            if regions:
                region = regions[0]
                if region.contains(point):
                    return (annotation_id, region)
        
        return None
    
    def get_all_annotation_keys(self) -> List[str]:
        """Get all annotation region keys in the view."""
        keys = []
        for key in dir(self.view):
            if key.startswith(self.REGION_KEY_PREFIX):
                keys.append(key)
        return keys


# View -> AnnotationManager mapping
_view_managers: Dict[int, AnnotationManager] = {}


def get_manager(view: sublime.View) -> Optional[AnnotationManager]:
    """Get or create an AnnotationManager for a view."""
    if not view.file_name():
        return None
    
    view_id = view.id()
    if view_id not in _view_managers:
        _view_managers[view_id] = AnnotationManager(view)
    
    return _view_managers[view_id]


class AnnotateAddCommand(sublime_plugin.TextCommand):
    """Command to add a new annotation to the selected text."""
    
    def run(self, edit):
        manager = get_manager(self.view)
        if not manager:
            sublime.status_message("SublimeAnnotate: Cannot annotate unsaved files")
            return
        
        # Get the first selection
        selection = self.view.sel()
        if not selection or selection[0].empty():
            sublime.status_message("SublimeAnnotate: Please select text to annotate")
            return
        
        region = selection[0]
        
        # Show input panel
        window = self.view.window()
        
        def on_done(content: str):
            if content.strip():
                manager.create_annotation(region, content.strip())
                sublime.status_message("SublimeAnnotate: Annotation added")
        
        window.show_input_panel(
            "Annotation:",
            "",
            on_done,
            None,
            None
        )
    
    def is_enabled(self) -> bool:
        """Enable only when there's a selection."""
        manager = get_manager(self.view)
        if not manager:
            return False
        
        selection = self.view.sel()
        return bool(selection and not selection[0].empty())


class AnnotateShowPopupCommand(sublime_plugin.TextCommand):
    """Command to show the annotation popup at cursor position."""
    
    def run(self, edit, annotation_id: str = ""):
        manager = get_manager(self.view)
        if not manager:
            return
        
        point = self.view.sel()[0].begin()
        
        # Find annotation at point
        result = manager.get_annotation_at_point(point)
        if not result:
            return
        
        annotation_id, region = result
        annotations = db.get_annotations(manager.file_path)
        
        annotation = None
        for ann in annotations:
            if ann.get('id') == annotation_id:
                annotation = ann
                break
        
        if not annotation:
            return
        
        content = annotation.get('content', '')
        timestamp = annotation.get('timestamp', '')
        
        # Build HTML popup
        html = self._build_popup_html(annotation_id, content, timestamp)
        
        # Show popup
        self.view.show_popup(
            html,
            sublime.HIDE_ON_MOUSE_MOVE_AWAY,
            point,
            400,
            200,
            self._on_navigate,
            region
        )
    
    def _build_popup_html(self, annotation_id: str, content: str, timestamp: str) -> str:
        """Build HTML for the annotation popup."""
        # Escape HTML in content
        content_escaped = content.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
        
        html = f"""
        <body id="sublime-annotate-popup">
            <style>
                body {{
                    background-color: #333;
                    color: #fff;
                    padding: 10px;
                    font-family: system-ui, -apple-system, sans-serif;
                    border-radius: 4px;
                }}
                .content {{
                    margin-bottom: 10px;
                    line-height: 1.4;
                }}
                .footer {{
                    border-top: 1px solid #555;
                    padding-top: 8px;
                    font-size: 0.85em;
                    display: flex;
                    justify-content: space-between;
                    align-items: center;
                }}
                .timestamp {{
                    color: #aaa;
                }}
                .actions a {{
                    color: #6af;
                    text-decoration: none;
                    margin-left: 10px;
                }}
                .actions a:hover {{
                    text-decoration: underline;
                }}
            </style>
            <div class="content">{content_escaped}</div>
            <div class="footer">
                <span class="timestamp">{timestamp[:10]}</span>
                <span class="actions">
                    <a href="edit:{annotation_id}">Edit</a>
                    <a href="delete:{annotation_id}">Delete</a>
                </span>
            </div>
        </body>
        """
        return html
    
    def _on_navigate(self, link: str):
        """Handle popup navigation (Edit/Delete)."""
        parts = link.split(':', 1)
        if len(parts) != 2:
            return
        
        action, annotation_id = parts
        
        if action == "edit":
            self.view.run_command("annotate_edit", {"annotation_id": annotation_id})
        elif action == "delete":
            self.view.run_command("annotate_delete", {"annotation_id": annotation_id})
    
    def is_enabled(self) -> bool:
        """Enable only when cursor is on an annotation."""
        manager = get_manager(self.view)
        if not manager:
            return False
        
        point = self.view.sel()[0].begin()
        return manager.get_annotation_at_point(point) is not None


class AnnotateEditCommand(sublime_plugin.TextCommand):
    """Command to edit an existing annotation."""
    
    def run(self, edit, annotation_id: str = ""):
        manager = get_manager(self.view)
        if not manager:
            return
        
        # If no annotation_id provided, try to find at cursor
        if not annotation_id:
            point = self.view.sel()[0].begin()
            result = manager.get_annotation_at_point(point)
            if result:
                annotation_id, _ = result
            else:
                return
        
        # Get current content
        annotations = db.get_annotations(manager.file_path)
        annotation = None
        for ann in annotations:
            if ann.get('id') == annotation_id:
                annotation = ann
                break
        
        if not annotation:
            return
        
        current_content = annotation.get('content', '')
        
        # Show input panel with current content
        window = self.view.window()
        
        def on_done(new_content: str):
            if new_content.strip():
                manager.update_annotation(annotation_id, new_content.strip())
                sublime.status_message("SublimeAnnotate: Annotation updated")
        
        window.show_input_panel(
            "Edit Annotation:",
            current_content,
            on_done,
            None,
            None
        )


class AnnotateDeleteCommand(sublime_plugin.TextCommand):
    """Command to delete an annotation."""
    
    def run(self, edit, annotation_id: str = ""):
        manager = get_manager(self.view)
        if not manager:
            return
        
        # If no annotation_id provided, try to find at cursor
        if not annotation_id:
            point = self.view.sel()[0].begin()
            result = manager.get_annotation_at_point(point)
            if result:
                annotation_id, _ = result
            else:
                return
        
        # Delete the annotation
        if manager.delete_annotation(annotation_id):
            sublime.status_message("SublimeAnnotate: Annotation deleted")
        else:
            sublime.status_message("SublimeAnnotate: Failed to delete annotation")
    
    def is_enabled(self) -> bool:
        """Enable only when cursor is on an annotation."""
        manager = get_manager(self.view)
        if not manager:
            return False
        
        point = self.view.sel()[0].begin()
        return manager.get_annotation_at_point(point) is not None


class AnnotateEventListener(sublime_plugin.EventListener):
    """Event listener for loading and saving annotations."""
    
    def on_load(self, view: sublime.View):
        """Load annotations when a file is opened."""
        manager = get_manager(view)
        if manager:
            manager.load_annotations()
    
    def on_post_save(self, view: sublime.View):
        """Sync annotations after file is saved."""
        manager = get_manager(view)
        if manager:
            manager.sync_annotations()
    
    def on_close(self, view: sublime.View):
        """Clean up when view is closed."""
        view_id = view.id()
        if view_id in _view_managers:
            del _view_managers[view_id]
    
    def on_selection_modified(self, view: sublime.View):
        """Show popup when cursor moves to an annotation."""
        manager = get_manager(view)
        if not manager:
            return
        
        # Check if auto-popup is enabled
        settings = sublime.load_settings("SublimeAnnotate.sublime-settings")
        if not settings.get("auto_show_popup", False):
            return
        
        selection = view.sel()
        if not selection:
            return
        
        point = selection[0].begin()
        result = manager.get_annotation_at_point(point)
        
        if result:
            # Small delay to avoid flickering during rapid cursor movements
            sublime.set_timeout(
                lambda: view.run_command("annotate_show_popup"),
                100
            )
    
    def on_hover(self, view: sublime.View, point: int, hover_zone: int):
        """Show popup when hovering over an annotation."""
        manager = get_manager(view)
        if not manager:
            return
        
        # Check if hover popup is enabled
        settings = sublime.load_settings("SublimeAnnotate.sublime-settings")
        if not settings.get("hover_show_popup", True):
            return
        
        # Only respond to text hover, not gutter or margin
        if hover_zone != sublime.HOVER_TEXT:
            return
        
        result = manager.get_annotation_at_point(point)
        if result:
            annotation_id, region = result
            
            # Show popup at hover point
            annotations = db.get_annotations(manager.file_path)
            annotation = None
            for ann in annotations:
                if ann.get('id') == annotation_id:
                    annotation = ann
                    break
            
            if annotation:
                content = annotation.get('content', '')
                timestamp = annotation.get('timestamp', '')
                
                # Build HTML popup
                html = self._build_hover_popup_html(annotation_id, content, timestamp)
                
                view.show_popup(
                    html,
                    sublime.HIDE_ON_MOUSE_MOVE_AWAY,
                    point,
                    400,
                    200,
                    lambda link: self._on_hover_navigate(view, link),
                    region
                )
    
    def _build_hover_popup_html(self, annotation_id: str, content: str, timestamp: str) -> str:
        """Build HTML for the hover popup."""
        content_escaped = content.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
        
        html = f"""
        <body id="sublime-annotate-popup">
            <style>
                body {{
                    background-color: #333;
                    color: #fff;
                    padding: 10px;
                    font-family: system-ui, -apple-system, sans-serif;
                    border-radius: 4px;
                }}
                .content {{
                    margin-bottom: 10px;
                    line-height: 1.4;
                }}
                .footer {{
                    border-top: 1px solid #555;
                    padding-top: 8px;
                    font-size: 0.85em;
                    display: flex;
                    justify-content: space-between;
                    align-items: center;
                }}
                .timestamp {{
                    color: #aaa;
                }}
                .actions a {{
                    color: #6af;
                    text-decoration: none;
                    margin-left: 10px;
                }}
                .actions a:hover {{
                    text-decoration: underline;
                }}
            </style>
            <div class="content">{content_escaped}</div>
            <div class="footer">
                <span class="timestamp">{timestamp[:10]}</span>
                <span class="actions">
                    <a href="edit:{annotation_id}">Edit</a>
                    <a href="delete:{annotation_id}">Delete</a>
                </span>
            </div>
        </body>
        """
        return html
    
    def _on_hover_navigate(self, view: sublime.View, link: str):
        """Handle hover popup navigation."""
        parts = link.split(':', 1)
        if len(parts) != 2:
            return
        
        action, annotation_id = parts
        
        if action == "edit":
            view.run_command("annotate_edit", {"annotation_id": annotation_id})
        elif action == "delete":
            view.run_command("annotate_delete", {"annotation_id": annotation_id})


class AnnotateListAllCommand(sublime_plugin.TextCommand):
    """Command to list all annotations in the current file."""
    
    def run(self, edit):
        manager = get_manager(self.view)
        if not manager:
            sublime.status_message("SublimeAnnotate: No file open")
            return
        
        annotations = db.get_annotations(manager.file_path)
        
        if not annotations:
            sublime.status_message("SublimeAnnotate: No annotations in this file")
            return
        
        items = []
        for ann in annotations:
            content = ann.get('content', '')
            # Truncate long content
            display_content = content[:50] + "..." if len(content) > 50 else content
            
            # Get line number
            region_start = ann.get('region_start', 0)
            line = self.view.rowcol(region_start)[0] + 1
            
            items.append([display_content, f"Line {line}"])
        
        def on_select(index: int):
            if index == -1:
                return
            
            annotation = annotations[index]
            region_start = annotation.get('region_start', 0)
            
            # Move cursor to annotation
            self.view.sel().clear()
            self.view.sel().add(sublime.Region(region_start, region_start))
            self.view.show(region_start)
            
            # Show popup
            sublime.set_timeout(
                lambda: self.view.run_command("annotate_show_popup"),
                100
            )
        
        self.view.window().show_quick_panel(items, on_select)
    
    def is_enabled(self) -> bool:
        manager = get_manager(self.view)
        return manager is not None and bool(db.get_annotations(manager.file_path))


def plugin_loaded():
    """Called when the plugin is loaded."""
    # Load annotations for all existing views
    for window in sublime.windows():
        for view in window.views():
            manager = get_manager(view)
            if manager:
                manager.load_annotations()
