# PlantUML to Draw.io Converter

This tool converts PlantUML Activity Diagram (Beta) code into a Draw.io compatible XML file (`.drawio`).

## Features
- Supports `start`, `stop`, `end`
- Supports Activities `:Action;`
- Supports Decisions `if (Condition) then (Label)`
- Basic sequential layout (Vertical stack)
- Generates editable Draw.io shapes (Swimlanes, Rhombus, Ellipse)

## Installation

1. Install Python 3.x
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

## Usage

1. Run the application:
   ```bash
   python main.py
   ```
2. Paste your PlantUML code into the text area.
   Example:
   ```plantuml
   start
   :Login;
   if (Password Correct?) then (yes)
     :Dashboard;
   else (no)
     :Show Error;
   endif
   stop
   ```
3. Click "Convert to Draw.io XML".
4. Save the file as `diagram.drawio`.
5. Open [Draw.io](https://app.diagrams.net/) or the desktop app and open the saved file.
6. You can now drag, drop, and reconnect the shapes as native Draw.io elements.

## Limitations
- Complex nested logic might require manual rearrangement in Draw.io.
- Currently supports basic Activity Beta syntax.
