# Product Requirement Document: SublimeAnnotate

## 1. Executive Summary
SublimeAnnotate is a plugin allowing developers and writers to attach "sticky notes" or comments to specific regions of text within a file. These annotations are stored metadata, meaning they do not clutter the actual source code or text file. This mimics the annotation experience found in PDF readers or Google Docs.

## 2. Core Objectives
1.  **Non-Destructive:** Annotations must never modify the contents of the source file.
2.  **Persistent:** Annotations must survive file closing, reopening, and Sublime Text restarts.
3.  **Adaptive:** Annotations must stay attached to their specific logical text even if lines are added or removed above the annotation.
4.  **Visual:** Users must be able to visually identify which text contains an annotation.

## 3. Functional Requirements

### 3.1 Creating Annotations
*   **Trigger:** User selects text and uses a command (Command Palette or Hotkey `Ctrl+Alt+Shift+A`).
*   **Input:** An input box appears (using Sublime's `window.show_input_panel`) to accept the comment text.
*   **Result:** The selected text is visually highlighted with an underline.

### 3.2 Viewing Annotations
*   **Passive State:** Annotated text has a distinctive underline or background color (customizable scope).
*   **Active State - Hover:** When the user hovers over the highlighted text, a styled popup automatically displays the comment content.
*   **Active State - Keyboard:** When the user places the cursor within the region (if `auto_show_popup` is enabled), the popup displays.
*   **Popup Actions:** The popup contains "Edit" and "Delete" links.

### 3.3 Editing/Deleting
*   **Edit:** Clicking an "Edit" button within the popup re-opens the input panel.
*   **Delete:** A "Delete" button within the popup removes the region and the data.
*   **Orphan Cleanup:** If the user deletes the text associated with an annotation, the annotation is automatically removed from the database.

### 3.4 Listing Annotations
*   **Quick Panel:** Users can view all annotations in the current file via a quick panel (`Ctrl+Shift+L`).
*   **Navigation:** Selecting an annotation from the list jumps the cursor to that location.

## 4. Technical Architecture & Approach

### 4.1 The Visual Layer (Sublime API)
We will utilize the `sublime.View` and `sublime.Region` APIs.

*   **Highlighting:** We use `view.add_regions()`.
    *   *Key:* A unique string key (e.g., `annotation_{id}`).
    *   *Flags:* We use `sublime.DRAW_NO_FILL` (to keep text readable) and `sublime.DRAW_SOLID_UNDERLINE`.
    *   *Icon:* Optional gutter icon (disabled by default, configurable via settings).
*   **Displaying Text:** We use `view.show_popup()`.
    *   This supports minihtml (a subset of HTML/CSS). This allows us to render the comment in a nice box with "Edit/Delete" links that trigger commands.
*   **Hover Detection:** We use the `on_hover` event listener to detect mouse hover over annotated regions.

### 4.2 The Logic Layer (Tracking)
*   **Region Persistence:** When calling `add_regions`, we include the flag `sublime.PERSISTENT`.
    *   *Why:* This forces Sublime Text to automatically adjust the start/end coordinates of the region as the user types elsewhere in the document.

### 4.3 The Data Layer (Storage Strategy)
Since we cannot touch the source file, we need a "Sidecar" storage strategy.

**Approach: Centralized JSON Store**
*   **Location:** `User/SublimeAnnotate/database.json`.
*   **Structure:** A dictionary where keys are the **absolute file paths**.
*   **Record Format:**
    ```json
    {
      "/path/to/project/main.py": [
        {
          "id": "uuid4_string",
          "region_start": 105,
          "region_end": 112,
          "content": "Refactor this function later",
          "timestamp": "2023-10-27T10:00:00"
        }
      ]
    }
    ```

### 4.4 The Sync Logic (Load/Save Cycle)
1.  **On File Load (`on_load`):** The plugin checks the JSON database for the file's path. If entries exist, it calculates the regions and applies `view.add_regions`.
2.  **On File Save (`on_post_save`):** The plugin iterates through all current annotation regions in the view, grabs their current start/end points, and updates the JSON database. This ensures that if the user moved text around, the new coordinates are saved to disk.

## 5. User Interface (UI) Design

*   **Highlight Style:** A subtle yellow underline (similar to a warning linter).
*   **Gutter Icon:** Optional - can be enabled via settings (default: disabled).
*   **Popup Design:**
    *   Dark grey background.
    *   White text for the comment.
    *   Small footer with links: `[Edit] [Delete]`.
    *   Timestamp display.

## 6. Configuration

Users can customize behavior via `SublimeAnnotate.sublime-settings`:

*   `annotation_scope`: Color scheme scope for highlighting (default: `region.yellow`)
*   `annotation_icon`: Gutter icon path/name, or `""` to disable (default: `""`)
*   `auto_show_popup`: Show popup on cursor movement (default: `false`)
*   `hover_show_popup`: Show popup on hover (default: `true`)
*   `draw_style`: Visual style for annotations (default: `"underline"`)

## 7. Keyboard Shortcuts

*   `Ctrl+Alt+Shift+A` - Add annotation
*   `Ctrl+Shift+E` - Edit annotation
*   `Ctrl+Shift+D` - Delete annotation
*   `Ctrl+Shift+L` - List all annotations

## 8. Risks & Limitations

1.  **External Edits:** If the file is edited in VS Code or Notepad, the coordinates in our JSON database will be out of sync.
    *   *Mitigation:* Upon loading, check if the file content length or hash matches the last save. If not, warn the user "Annotations may be displaced." *(Not implemented in V1)*
2.  **File Movement:** If the user renames the file, the link to the database is lost.
    *   *Mitigation:* None for V1 (Manual re-entry required).

## 9. Implementation Status

**Completed Features:**
- ✅ Core annotation creation with text selection
- ✅ JSON persistence with UUID-based storage
- ✅ Visual highlighting with underlines
- ✅ Hover-triggered popup display
- ✅ Edit/Delete actions in popup
- ✅ Quick panel listing all annotations
- ✅ Orphan cleanup on text deletion
- ✅ Configurable settings (scope, icon, popup behavior)
- ✅ Keyboard shortcuts
- ✅ Command palette integration

**Deferred/Optional Features:**
- File hash validation for external edits
- File rename tracking
- Custom gutter icon themes
