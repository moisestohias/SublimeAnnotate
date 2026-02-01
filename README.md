# SublimeAnnotate

A Sublime Text plugin for attaching sticky notes and comments to specific text regions without modifying your source files.

## Features

- **Non-destructive**: Annotations are stored as metadata, never modifying your source files
- **Persistent**: Annotations survive file closing, reopening, and Sublime Text restarts
- **Adaptive**: Annotations stay attached to their text even when lines are added or removed
- **Visual**: Annotated text is highlighted with a yellow underline (gutter icon optional)
- **Interactive**: Hover over annotated text to see the popup, or use keyboard navigation

## Installation

1. Copy this folder to your Sublime Text `Packages` directory
2. Restart Sublime Text or use "Reload Sublime Text" from Command Palette

## Usage

### Creating Annotations

1. Select the text you want to annotate
2. Use **Command Palette** → `SublimeAnnotate: Add Annotation`
3. Or use the shortcut: `Ctrl+Alt+Shift+A`
4. Enter your comment in the input panel

### Viewing Annotations

- **Hover**: Move your mouse over highlighted text to see the popup automatically
- **Keyboard**: Place cursor within highlighted text (requires `auto_show_popup: true`)
- **Command**: Use **Command Palette** → `SublimeAnnotate: Show Annotation Popup`
- The popup displays the comment with Edit/Delete options

### Editing Annotations

- Click "Edit" in the popup
- Or use **Command Palette** → `SublimeAnnotate: Edit Annotation`
- Or use shortcut: `Ctrl+Shift+E`

### Deleting Annotations

- Click "Delete" in the popup
- Or use **Command Palette** → `SublimeAnnotate: Delete Annotation`
- Or use shortcut: `Ctrl+Shift+D`

### Listing All Annotations

- Use **Command Palette** → `SublimeAnnotate: List All Annotations`
- Or use shortcut: `Ctrl+Shift+L`
- Jump to any annotation from the quick panel

## Configuration

Edit `Preferences` → `Package Settings` → `SublimeAnnotate` → `Settings`:

```json
{
    "annotation_scope": "region.yellow",
    "annotation_icon": "",
    "auto_show_popup": false,
    "hover_show_popup": true,
    "draw_style": "underline"
}
```

### Settings Explained

- `annotation_scope`: Color scheme scope for highlighting (e.g., `region.yellow`, `region.red`)
- `annotation_icon`: Gutter icon path/name, or `""` to disable (default: disabled)
- `auto_show_popup`: Show popup when cursor moves onto annotation (default: false)
- `hover_show_popup`: Show popup when hovering over annotation (default: true)
- `draw_style`: Visual style for annotations

## Storage

Annotations are stored in `User/SublimeAnnotate/database.json` as metadata linked to absolute file paths.

## Keyboard Shortcuts

- `Ctrl+Alt+Shift+A` - Add annotation
- `Ctrl+Shift+E` - Edit annotation
- `Ctrl+Shift+D` - Delete annotation  
- `Ctrl+Shift+L` - List all annotations

## Requirements

- Sublime Text 3 or 4
- Python 3.8+

## License

MIT
