# OpenRCT2 Object Selector

A tool for sorting through a large collection of OpenRCT2 objects. It finds duplicate files, color variants and
objects with problems. You keep or reject whole themes (scenery groups) or single objects in a web editor, then
export a landscape that loads exactly what you kept.

## Requirements

* Windows with OpenRCT2 installed and set up with RollerCoaster Tycoon 2
* Python 3.12 or newer
* [uv](https://docs.astral.sh/uv/)
* [Node.js](https://nodejs.org/), to build the editor page
* [just](https://just.systems/), to run the commands below

## Installation

```bash
just install
just web
```

## Usage

1. Read your objects and group them. This takes a minute or two the first time and is quick afterwards:

   ```bash
   just prepare
   ```

2. Start the editor and open the address it prints (normally http://127.0.0.1:8737):

   ```bash
   just serve
   ```

3. In **Themes**, keep or reject whole scenery groups. In **Objects**, decide single objects. Keyboard keys work on
   the outlined card: `K` keep, `A` keep all colors, `R` reject, `L` decide later, `F` follow its themes, `Z` undo,
   arrow keys move. Every change is saved at once; the status bar shows when everything is saved. **Options**
   turns the Undo notice after each choice on or off; `Z` undoes your last choice either way. Right-click any card
   or panel for the same choices in a menu; in a theme's panel, the menu also shows an object's details in
   **Objects**. Each tab keeps its place, so switching between **Themes**, **Objects** and **Rides** and back brings
   you to the same spot.

4. Click **Export** and pick the park to start from: a landscape, a scenario or a saved game. The new park is
   saved beside it under the name you give, and the one you started from stays as it is. Each selection remembers
   its export setup, so the dialog opens the way you left it.

An object with no choice of its own follows its themes: it is kept if any of its themes is kept. Deciding a theme
never changes objects you decided one by one. In a theme's panel, a green number on an object counts the other kept
themes that hold it too.

The status bar warns in red when you keep more objects of one kind than a park can hold, and names each kind over
its limit.

**Objects** lists scenery, paths, land and water, and park buildings. **Rides**, the red tab, lists rides and,
apart from them, shops and stalls. Rides can be narrowed by category and ride type, and grouped by ride type; stalls by what they sell.
The panel shows a ride's cars from four sides, and for footpaths the other objects that share the same path, queue
line or railings. Themes only ever include scenery, so rides, paths and land are decided one by one.

**Selections** holds several named sets of decisions. There you can also:

* import a landscape, scenario or saved game, turning its scenery groups into kept themes. You can take
  everything the park loads or only what its map and rides use;
* combine two selections (union, intersection, difference or symmetric difference) into a new one.

### Removing objects from your library

Objects you added yourself can leave your library: right-click one and choose **Remove from the library**, then
confirm in the red dialog. A card that stands for a color set removes every color in it. A theme offers two
choices: remove only the theme, or the theme with all its custom objects. Objects that come with OpenRCT2 always
stay.

The files move to the `object_quarantine` folder beside your `object` folder, so OpenRCT2 stops loading them, and
you can move them back by hand. The selector records every removal. Opening a park that includes a removed object
may bring it back into your object folder.

### What an export does to a park

An export adds the objects you keep and never disturbs what the park uses: the map, the rides and every object
they rely on stay exactly as they were. The dialog shows the full list of changes before anything is written.

* Kept objects the park lacks are added. New rides and themes are available at once or join the research queue,
  as you choose.
* Rejected objects the park loads but uses nowhere are removed.
* Rejected scenery that is on the map becomes passive: it stays where it is, and the player can no longer build
  it. Rides, paths, land and entrances in use have no passive state, so they stay buildable and the dialog lists
  them.
* Objects you have not decided stay as they are, unless you choose to remove the unused ones or to make the used
  ones passive.
* Water, climate and guest objects always stay, as does the last object of a kind every park needs.
* Paths from RollerCoaster Tycoon 2 and its expansion packs, such as the Time Twister Circuit FootPath, go in as
  OpenRCT2's own surfaces, queues and railings that look the same. OpenRCT2 opens these paths only in that form.

### Working together

`just serve --expose` also lets other devices on your network open the editor, at the address it prints. The editor
has no password, so use this only on a network you trust.

Everyone opens the address of that one running editor, and can work on the same selection at the same time:

* A change anyone saves shows up on every open page within a second. The status bar says when it came from someone
  else.
* Undo puts back only your own choices. A choice someone else changed after you keeps their version, and the status
  bar says how many were left as they are.
* If the connection drops, the status bar says so, and the page reconnects and catches up on its own.
* Options are saved per browser, so each person picks their own.

`uv run objectselector paths` shows which folders the selector uses. Your selections are stored apart from the
catalog, so indexing again never loses them.

## Development

```bash
just format
just check
just web-check
```

`just test-integration` also reads the objects installed on this computer. Run `just` to see every command.
