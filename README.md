<div align="center">

**Language / 语言:** **English** · [中文](README_CN.md)

</div>

# Steam Family Library Gallery

Turn your whole family's Steam library into a **cover-filled, searchable, offline gallery** you can open with a double click.

Not another cold JSON / CSV list — an actual picture book of your games.

- 🖼️ **Covers included**: every game gets its vertical cover art, like browsing a physical collection
- 🔍 **Search & sort**: find games by name, sort by AppID, instant response
- 📴 **Fully offline**: produces one HTML page + an images folder; double-click to open, no server, no internet
- 🔒 **Zero data leak**: everything runs on your own machine — no login, no network calls, no uploads
- 🪶 **Zero dependencies**: Python only, nothing to `pip install`

---

## How is this different from other exporters?

There are already tools that export a Steam library (the ones producing JSON / CSV). They are great at **getting the list data**.

This tool does something else: **turning the family library into a nice, browsable, searchable gallery**.

| | List exporters | This tool |
|---|---|---|
| Output | JSON / CSV (for programs or Excel) | Web gallery with covers (for humans) |
| Cover art | Not included | ✅ Fully preserved |
| How to open | Needs spreadsheet software | Double-click the page, view in browser |
| Search & sort | None | ✅ Built in |
| Sharing | Send a data file | Send a folder — recipient double-clicks to view |

If you want a spreadsheet of games, those tools are a better fit. If you want a picture book you can flip through and share with family and friends — you're in the right place.

---

## What does it do?

When you open the Steam Family Library page in your browser, the browser has already downloaded every game's **name, AppID, and cover image** to your machine. This tool simply extracts that data from the browser's network capture ("HAR") and turns it into a beautiful offline gallery.

**It does not log into your account, call any Steam API, go online, or collect any information.**

---

## Step 1: Install Python (once)

1. Open <https://www.python.org/downloads/>
2. Click the big **Download Python** button
3. Run the installer, **make sure to check `Add Python to PATH` at the bottom**, then click Next all the way

How to confirm it worked? Press `Win + R`, type `cmd`, press Enter, then in the black window type:

```
python --version
```

If you see a version number (e.g. `Python 3.12.0`), you're good.

> Already have Python? Skip this step.

---

## Step 2: Capture the network log (the important part)

This means: let the browser record "everything that happened while loading the family library" into a `.har` file.

### 2.1 Open Developer Tools

1. Log into Steam using Chrome or Edge
2. Open the family library page (avatar in top-right of the store → Family → View Family Library)
3. Press **F12** (on a laptop you may need `Fn + F12`)
4. A panel appears on the right or bottom of the browser

### 2.2 Set up the capture

1. In that panel, find and click the **Network** tab at the top
2. Make sure the red record dot ● at the top-left is **on** (recording)
3. Find **Preserve log** and check it — important, otherwise the log gets cleared as you scroll

### 2.3 Load all games

1. Back on the page, click **View All / Show All Games**
2. **Slowly scroll to the very bottom**, keep scrolling until no new games appear
3. Wait a few seconds so all cover images finish loading

### 2.4 Save the HAR file

1. Go back to the Developer Tools panel
2. **Right-click** in an empty area
3. Find something like **Save all as HAR with content** and click it
4. Choose where to save it (e.g. Desktop), any filename works, e.g. `library.har`

> ⚠️ Make sure to pick the option with **"with content"**, otherwise cover images won't be saved.
> Some browser versions just say `Save all as HAR` — choose the one that includes content.

---

## Step 3: Run the tool

Download this repository (click the green **Code** button → **Download ZIP**), extract it anywhere on your computer.

Then **open a command line inside that folder**:

- Tip: type `cmd` in the folder's address bar and press Enter

Drag the HAR file from step 2 **into this folder** (avoids typing the path wrong).

Run one command:

```
python run.py library.har
```

> Replace `library.har` with your actual filename.
> Tip: after typing `python run.py `, just **drag the HAR file into the window** and the path fills in automatically.

You'll see progress like:

```
==================================================
Steam Family Library Exporter
==================================================
[1/3] Reading HAR: library.har
[2/3] Extracting games...
       Found 526 games
[3/3] Extracting covers...
       Found 523 covers

[Done] Output: My Game Library
...
All done! Open this folder: My Game Library
```

---

## Step 4: View the result

Open the generated `My Game Library` folder and double-click **`index.html`** — your gallery opens in the browser.

Inside you can:
- 🔍 Search by game name or AppID
- 🔤 Toggle sorting by name / AppID
- 🖱️ Click a game card to open its Steam store page

**Want to share it?** Zip the whole `My Game Library` folder and send it. The recipient just double-clicks `index.html` — nothing to install, no internet needed.

---

## FAQ

**Q: It says "no games found" when I run it?**
A: Usually step 2 wasn't done fully. Make sure you clicked "View All", scrolled to the very bottom, and checked Preserve log, then capture again.

**Q: Many games have no cover?**
A: Images take time to load during capture. After scrolling to the bottom, wait a few seconds until covers appear, then save the HAR.

**Q: The HAR file is huge (hundreds of MB) — is that normal?**
A: Yes, with a big family library the HAR gets large. The tool handles it; it just takes a bit longer to read.

**Q: Do I have to use Chrome / Edge?**
A: Recommended. Other browsers work too, as long as they can export a HAR "with content".

**Q: Is my data safe?**
A: Everything happens locally. The tool never goes online, uploads, or collects anything. The HAR file itself contains your login cookie, though — **delete it when you're done**, and never share it.

---

## Files

| File | Purpose |
|---|---|
| `run.py` | One-command entry point — this is all you run |
| `parse_har.py` | Extracts game names, AppIDs and covers from the HAR |
| `build_page.py` | Generates the offline HTML gallery |
| `README.md` | This document (English) |
| `README_CN.md` | 中文版说明 |

## License

MIT — use it however you like. Just give a shout if you modify it.
