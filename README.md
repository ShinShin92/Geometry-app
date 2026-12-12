# Geometry Studio

A desktop geometry workspace for Windows built with **Python**, **Kivy 2.3.2** and
**KivyMD 2.0.0**. Geometry Studio pairs an interactive Cartesian canvas with a
real geometry engine and a deterministic, fully offline command agent.

The interface is a custom dark industrial layout: deep black background, charcoal
surfaces, orange accents and flat, high-contrast controls. No web view, HTML, CSS,
JavaScript, Electron, Qt or Tkinter is used anywhere in the application.

![Geometry Studio](docs/screenshot.png)

## Highlights

- **Interactive Cartesian canvas** with an adaptive 1-2-5 grid, labelled ticks,
  X/Y axes, smooth zoom, pan and a live cursor readout.
- **A real geometry engine**: points, segments, lines, rays, circles, polygons,
  angles, intersections, distances, areas and coordinate transforms. Shapes share
  `PointObject` instances, so moving a point moves every dependent shape.
- **20 construction and measurement tools** with previews, snapping, undo and
  redo, plus selection and drag editing.
- **Local agent** that parses typed geometry commands. It is a rule engine, not
  an AI service: no API keys, no network calls, no hidden state. Multi-line
  commands are applied atomically and rolled back on error.
- **UTF-8 scene files** that preserve Persian and English object names
  (`ensure_ascii=False`), with open/save dialogs and JSON validation.
- **Undo/redo history**, object inspector, live measurements, customizable
  display settings and collapsible side panels.

## Requirements

- Windows 10 or Windows 11
- Python 3.11 or newer (tested with Python 3.14.11)
- A working OpenGL 2.1+ driver (integrated GPUs are fine)

Runtime dependencies are pinned in `requirements.txt`:

```text
kivy==2.3.2
kivymd==2.0.0
```

## Install

```powershell
cd C:\Geometry-app
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

For development and tests:

```powershell
pip install -r requirements-dev.txt
```

## Run

```powershell
.\.venv\Scripts\python.exe main.py
```

You can also use `python -m geometry_app` from an activated virtual environment.

The window opens at 1440×900, is resizable, and enforces a 1024×640 minimum so
the toolbar and both side panels always remain usable.

## Canvas controls

| Input | Action |
| --- | --- |
| Left click | Use the active tool / select an object |
| Shift + left click | Add or remove from the selection |
| Left drag (Select tool) | Move the selected geometry |
| Right or middle drag | Pan the workspace from any tool |
| Mouse wheel | Zoom at the cursor |
| `+` / `-` | Zoom in / out |
| `F` | Fit the whole scene |
| `Ctrl+0` | Reset the view |
| `Esc` | Cancel the current construction |
| `Enter` | Close a polygon |
| `Delete` / `Backspace` | Delete the selection |

### Keyboard shortcuts

| Key | Tool | Key | Tool |
| --- | --- | --- | --- |
| `V` | Select / move | `P` | Point |
| `H` | Pan | `S` | Segment |
| `L` | Line | `R` | Ray |
| `C` | Circle | `G` | Polygon |
| `M` | Midpoint | `D` | Distance |
| `N` | Angle | `A` | Area |
| `T` | Translate dialog | | |

`Ctrl+Z` undoes, `Ctrl+Y` redoes, `Ctrl+S` saves, `Ctrl+O` opens and `Ctrl+N`
starts a new scene.

## Tools

- **Selection**: Select / move, Pan view
- **Construction**: Point, Segment, Line, Ray, Circle, Polygon, Midpoint,
  Intersection, Perpendicular, Parallel
- **Measurements**: Distance, Angle, Area, Coordinates
- **Transforms**: Translate, Rotate, Scale, Reflect (numeric dialogs)

Tool previews snap to existing points first and then to the grid. Point snapping
and grid snapping can be toggled independently in the sidebar; the grid step,
angle snapping and display options are also configurable there.

## Local agent

Open the **LOCAL AGENT** panel on the right and type one command per line (or
separate commands with `;`). The footer and help dialog contain the same
reference.

```text
point A 3 4
point 3 4
segment A B
segment (0,0) (4,3) as base
line A B
ray A B
circle O 5 as c1
circle O through B
polygon A B C D as quad
midpoint M A B
intersection seg1 c1
distance A B
angle A B C
area poly1
area A B C
translate A 2 1
rotate A 45
rotate A 45 about B
scale A 2 about O
reflect A across O X
delete A
list
clear
help
```

Coordinates may be written as `(x,y)` or `x,y`. For `reflect`, the two names
after `across` are points that define the mirror line: `reflect A across O B`
flips `A` over line `OB`. Persian and Arabic digits (`۰۱۲۳۴۵۶۷۸۹`) are accepted,
and object names may use Persian letters. Every command uses the same document
model and geometry engine as the mouse tools.

## Scene files

Scenes are UTF-8 JSON documents with the `geometry-app.scene` format. They can
be saved and reopened from the toolbar, `Ctrl+S` / `Ctrl+O`, or the agent panel.
Object names, construction dependencies, colors and auxiliary construction
points are preserved. A minimal scene looks like this:

```json
{
  "format": "geometry-app.scene",
  "version": 1,
  "objects": [
    {"kind": "point", "name": "A", "x": 0.0, "y": 0.0},
    {"kind": "point", "name": "B", "x": 4.0, "y": 3.0},
    {"kind": "segment", "name": "seg1", "a": "A", "b": "B"}
  ]
}
```

The default save location is `scene.json` in the project folder. Files are
written with `ensure_ascii=False`, so Persian names stay readable on disk.

## Project layout

```text
main.py                     Application entry point (Kivy config + launch)
geometry_app/
  app.py                    MDApp controller: actions, shortcuts, files, agent
  config.py                 Window, scene and snap constants
  utils.py                  Numeric helpers and safe formatting
  core/
    vector.py               Vec2 math
    shapes.py               Point/shape model with shared references
    measurements.py         Distances, angles, areas, intersections helpers
    intersections.py        Line/circle/polygon intersections
    transforms.py           Translate/rotate/scale/reflect
    document.py             Object store, naming, deletion, JSON serialization
    snapping.py             Grid and angle constraints
    viewport.py             World <-> screen mapping, zoom/pan/fit
  state/
    __init__.py             AppState: document, viewport, history, selection
    history.py              Undo/redo snapshots
  agent/
    schema.py               AgentResponse schema
    parser.py               Persian digits, coordinates, command verbs
    agent.py                Deterministic command engine and help text
  render/
    clip.py                 Liang-Barsky line clipping
    painter.py              Kivy graphics primitives and text cache
    objects.py              Shape/label/annotation drawing
  tools/
    catalog.py              Tool metadata and groups
    implementations.py      Interactive tool state machines
    __init__.py             Tool factory
  ui/
    theme.py                Orange/black design tokens
    widgets.py              Reusable KivyMD widgets and toast
    canvas.py               Workspace rendering and mouse routing
    toolbar.py              Top command bar
    sidebar.py              Collapsible tool/settings sidebar
    inspector.py            Properties and local-agent chat
    statusbar.py            Cursor, counts, zoom and messages
    dialogs.py              Help, file, transform and clear dialogs
    root.py                 Shell layout and panel visibility
tests/                      Geometry, agent, clipping, encoding and GUI tests
```

## Tests

```powershell
# Fast unit and import tests
.\.venv\Scripts\python.exe -m pytest -q

# Include the real-window smoke test (opens a desktop window)
$env:GEOMETRY_GUI_TESTS = "1"
.\.venv\Scripts\python.exe -m pytest -q
```

The suite covers vector math, measurements, intersections, transforms, viewport
mapping, clipping, document serialization, Persian UTF-8 round-trips, the agent
(including atomic rollback), undo/redo state, tool catalog consistency and a real
window smoke test that exercises drawing, selection, dragging, undo, zoom and
help/dialog construction.

## Design and engineering notes

- The geometry engine is pure Python and independent of Kivy; the renderer and
  tools consume the same objects through the document model.
- Shapes keep references to `PointObject` instances instead of copying
  coordinates. Perpendicular and parallel constructions use hidden auxiliary
  points, which are excluded from interaction and serialized as helpers.
- The canvas is drawn with the Kivy graphics API (`Line`, `Ellipse`, `Mesh`,
  `Rectangle`, `CoreLabel` textures). KivyMD supplies the shell widgets, buttons,
  fields, dialogs and typography. No default Kivy window chrome or stock app
  template is used.
- Dialogs are declarative KivyMD 2.0 composites built from
  `MDDialogHeadlineText`, `MDDialogSupportingText`, `MDDialogContentContainer`
  and `MDDialogButtonContainer`.
- Persian labels use Tahoma when available so the canvas and UI can render
  non-Latin names without missing glyphs.
