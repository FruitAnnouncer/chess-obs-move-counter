# Chess.com Move Counter for OBS

A lightweight tool that automatically displays the current move number from the Chess.com analysis board in an OBS Studio text source. Designed for chess streamers and content creators who want a customizable move counter while reviewing games.

**Version 1.0** · Local connection · Automatic reconnection · No external server required

## Features

- Automatically updates as you navigate forward or backward through a game or explore alternative lines.
- Displays the number of the last played move, not the next move number in the FEN string.
- Uses a regular OBS text source, so you can customize the font, size, color, outline and position directly in OBS.
- Reconnects automatically if OBS or Chess.com is restarted, regardless of which is opened first.
- Requires no Chess.com API key, OBS WebSocket configuration or third-party Python packages.

## Requirements

- [OBS Studio](https://obsproject.com/)
- A Python installation compatible with your version of OBS Studio
- A desktop browser with [Tampermonkey](https://www.tampermonkey.net/)
- A Chess.com analysis board

The initial target platform is Windows with Google Chrome. Other browsers and operating systems may work, but have not been verified in a complete real-world setup.

## Installation

Download the two scripts from this repository:

| File | Purpose |
| --- | --- |
| [`chess_move_counter.user.js`](chess_move_counter.user.js) | Reads the move number from Chess.com and sends it to OBS. |
| [`chess_move_obs.py`](chess_move_obs.py) | Receives the move number and updates the selected OBS text source. |

You can open either file on GitHub to inspect the source code before using it. To save a script, open the file, select **Raw** and save the raw source, keeping the original file extension. Alternatively, download the repository using **Code → Download ZIP** and extract it.

### 1. Set up Tampermonkey

1. Install Tampermonkey from its [official website](https://www.tampermonkey.net/).
2. Open the Tampermonkey dashboard and create a new userscript using the **+** button.
3. Delete the default template and paste the complete contents of `chess_move_counter.user.js`.
4. Save the script (`Ctrl+S` on Windows) and make sure it is enabled.
5. Open or reload a Chess.com analysis page.

**Chrome users:** If userscripts are blocked, open `chrome://extensions/`, select **Details** for Tampermonkey and enable **Allow User Scripts** (if available). This permission allows Tampermonkey to execute user-provided code; only enable scripts you trust. The exact setting may vary depending on your browser version.

### 2. Configure Python in OBS

1. Install a compatible version of [Python](https://www.python.org/downloads/) if you do not already have one. On 64-bit Windows, use a 64-bit Python installation.
2. In OBS, open **Tools → Scripts → Python Settings**.
3. Set the Python installation path to the folder containing `python.exe`, not to the executable itself.
4. Restart OBS if necessary and confirm that Python is loaded.

If you do not know where Python is installed, open Windows Command Prompt and run:

```cmd
py -0p
```

Alternatively, if `python` is available on your PATH:

```cmd
python -c "import sys; print(sys.base_prefix)"
```

The second command prints the base installation directory. OBS supports different Python versions depending on the OBS release, so check that your installed version is compatible rather than assuming the newest Python version will work. See the [OBS scripting documentation](https://docs.obsproject.com/scripting.html) for more information.

### 3. Add the move counter to OBS

1. In your OBS scene, add a **Text (GDI+)** source on Windows. Name it `Move Counter` or anything you like.
2. Open **Tools → Scripts**.
3. Click **+** and select `chess_move_obs.py`.
4. Select the script in the list on the left.
5. Choose your text source in the **Text source** dropdown.
6. Close the script window and customize the appearance of the text source as usual.

The text source may be blank or display its previous value until the first move number is received.

## Usage

Open a [Chess.com analysis board](https://www.chess.com/analysis) and navigate through a game. The OBS text source will update automatically. No manual connection or pairing is necessary.

The counter displays one number for both the white and black moves in each full move:

| Position | OBS display |
| --- | ---: |
| Starting position | 0 |
| 1. e4 | 1 |
| 1. ... e5 | 1 |
| 2. d4 | 2 |
| 2. ... d5 | 2 |
| 3. Nf3 | 3 |

Going backward updates the counter accordingly. OBS can be started before or after opening Chess.com. If OBS is closed and reopened, the browser script will automatically retry the connection and resend the current move number, even if the board has not changed.

For reliable results, keep only one Chess.com board tab open while using the counter. This tool is intended for game analysis and review, not for providing assistance during live competitive games.

## How it works

```text
Chess.com board (FEN)
        |
        v
Tampermonkey userscript
        |
        | HTTP POST to 127.0.0.1:8765/move
        v
OBS Python script
        |
        v
Selected OBS text source
```

The userscript reads the board's FEN (Forsyth–Edwards Notation) through Chess.com's internal board interface. FEN contains the fullmove number and the side to move. To display the last played move, the script subtracts one from the fullmove number when White is to move.

The browser checks the board every 250 ms, resends the current value every 2 seconds when connected, and retries failed requests after 1 second. OBS checks for new values every 200 ms. Actual update times may vary depending on browser scheduling and system load.

### Privacy and security

- The browser script sends only the calculated move number, not the full FEN, game history, account details or credentials.
- The OBS HTTP server binds exclusively to the local loopback address `127.0.0.1` on port `8765`.
- Neither script sends data to an external server or downloads additional executable code.
- The userscript requests access to the Chess.com page context and permission to send HTTP requests to the local server.
- The local endpoint is not authenticated. Other software running on the same computer could send values to it. Do not expose or forward this port to the internet.

## Troubleshooting

Open the browser developer console (`F12`, then **Console**) and filter for `Chess OBS`. In OBS, check **Tools → Scripts → Script Log** for Python errors.

| Problem or message | What to check |
| --- | --- |
| No browser console output | Make sure Tampermonkey and the userscript are enabled, userscript execution is allowed, and the Chess.com page has been reloaded. |
| `Chessboard not found` | Open a Chess.com page with a loaded analysis board. |
| `Game interface not found` | Check that the board is fully loaded and that Tampermonkey can access the page context. Chess.com may also have changed its internal interface. |
| `OBS not reachable. Retrying automatically.` | Start OBS and confirm that the Python script has loaded successfully. The browser will retry automatically. |
| OBS shows the script name but no description or options | Check **Python Settings**, the installed Python version and the OBS Script Log. |
| Text source dropdown is empty | Create a supported text source first, then reopen the script window or reload the script if needed. |
| `Could not start local server` | Port 8765 may already be in use. Remove duplicate copies of the OBS script or stop the conflicting local service. |
| The console says `Move sent`, but the text does not change | Verify that the correct text source is selected and visible in the active scene. |
| The counter jumps between unrelated numbers | Close other Chess.com board tabs. Multiple tabs can send competing values. |
| The counter stops updating while the browser is minimized | Browser background-tab throttling can delay polling. Keep the analysis tab active or check the browser's performance settings. |

A successful browser connection should produce messages like:

```text
[Chess OBS] Script started (v1.0)
[Chess OBS] Connected to OBS
[Chess OBS] Move sent: 36
[Chess OBS] Move sent: 37
```

## Compatibility and limitations

| Environment | Status |
| --- | --- |
| Windows + Chrome + Tampermonkey | Initial development platform; earlier versions tested in use. |
| Edge, Brave, Opera and Vivaldi | Expected to work; not verified. |
| Firefox and Safari | Not verified; userscript execution and permissions may differ. |
| macOS and Linux | Not verified in OBS. |

The Python script recognizes OBS GDI+ and FreeType 2 text sources. Cross-platform support has not been confirmed. A full end-to-end test of the final v1.0 release across browsers and operating systems is still pending.

Chess.com's board interface is internal and is not a documented public API. Future changes to the website may break the userscript. The current version also does not coordinate multiple Chess.com tabs or clear the last displayed number when the browser is disconnected.

## Feedback and contributions

Bug reports, compatibility feedback and suggestions are welcome through the repository's **Issues** tab. When reporting an issue, please include your operating system, browser, Tampermonkey version, OBS version, Python version and any relevant console or OBS script log messages. Remove private information before sharing logs.

---

Independent community project. Not affiliated with, endorsed by or sponsored by Chess.com, OBS Studio or Tampermonkey.
