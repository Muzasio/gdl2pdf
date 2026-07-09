# gdl2pdf
Rate-limited gallery-dl wrapper that downloads image galleries and combines them into a single ordered PDF.

# gdl2pdf

A thin wrapper around [gallery-dl](https://github.com/mikf/gallery-dl) that downloads an image gallery and combines the results into a single, correctly-ordered PDF.

Built for personal archival — saving multi-image posts (guides, cheatsheets, threads) you already have legitimate access to, in a format you can read offline.

## Disclaimer

This tool automates actions a logged-in user could already perform manually: viewing a page and saving its images one at a time. It does not bypass paywalls, authentication, or any access control — it only works on content the account it's configured with (or the public, if no account is configured) can already view.

Automating access to a site is typically against that site's Terms of Service, regardless of rate limiting, scale, or intent. This applies to Facebook and most other platforms `gallery-dl` supports. Use of this tool is at your own discretion and risk. It is intended for occasional personal use, not bulk or commercial scraping.

## Requirements

- Python 3
- `gallery-dl`
- `Pillow`

```bash
pip install gallery-dl Pillow --break-system-packages
```

## Install

```bash
mkdir -p ~/.config/gdl2pdf
mv gdl2pdf ~/.local/bin/gdl2pdf
chmod +x ~/.local/bin/gdl2pdf
mv gallery-dl.conf ~/.config/gdl2pdf/gallery-dl.conf
```

Confirm `~/.local/bin` is on PATH:

```bash
echo $PATH | tr ' ' '\n' | grep local/bin
```

If missing (fish shell):

```fish
fish_add_path ~/.local/bin
```

## Usage

```bash
gdl2pdf "<url>"
```

Works with any URL `gallery-dl` supports (Facebook, Reddit, Imgur, Twitter/X, and dozens more — see [gallery-dl's supported sites list](https://github.com/mikf/gallery-dl/blob/master/docs/supportedsites.md)).

Override auto-naming:

```bash
gdl2pdf "<url>" -d my_folder -o my_output.pdf
```

### Authentication (private/restricted content only)

Not needed for public content. If a page requires login to view, export your session cookies to `~/.config/gdl2pdf/cookies.txt` in Netscape format — gdl2pdf picks this up automatically if present.

1. Use a cookie-export browser extension (e.g. "Get cookies.txt LOCALLY").
2. Export cookies for the specific site only (avoid "export all cookies," which includes unrelated sessions).
3. Save as `~/.config/gdl2pdf/cookies.txt`.
4. **Delete this file when you're done.** It grants access to your account for as long as the session remains valid — treat it like a password, and never commit it to version control (see `.gitignore`).

### Facebook-specific URL handling

Facebook share-links (`facebook.com/share/p/...`) and `multi_permalinks=` group URLs aren't recognized directly by gallery-dl's extractor. `gdl2pdf` automatically resolves and converts these to the required permalink format:

```
https://www.facebook.com/groups/<group_id>/permalink/<post_id>/
```

If automatic resolution fails, open the link in a browser and pass the resolved post URL instead.

## How it works

1. Resolves platform-specific link formats (currently: Facebook share-links and multi-permalink URLs) into a format `gallery-dl` accepts.
2. Best-effort fetches the page title for auto-naming output files.
3. Runs `gallery-dl` with configurable rate limiting.
4. Naturally sorts and combines downloaded images into a single PDF via Pillow.

## Configuration

`~/.config/gdl2pdf/gallery-dl.conf`:

```json
{
    "extractor": {
        "facebook": {},
        "sleep-request": 4.0,
        "sleep": [2, 6],
        "sleep-extractor": 3.0
    },
    "downloader": {
        "rate": "200k",
        "retries": 5,
        "timeout": 30
    }
}
```

Adjust `sleep` values upward if a site starts rate-limiting or serving verification challenges.

## Limitations

- No handling for interactive challenges (captchas, login checkpoints) — a run interrupted this way fails and must be restarted.
- Title-based auto-naming depends on each site's HTML structure and may fall back to a generic name.
- Corrupted or unreadable downloaded files are skipped during PDF assembly and reported, not treated as fatal.

## Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| `Unsupported URL` | URL shape not recognized by gallery-dl's extractor | Use a permalink-style URL; see Facebook-specific handling above |
| gallery-dl exits non-zero | Expired/missing cookie, rate limit, or dead link | Refresh cookies if needed; confirm the content is still accessible in-browser |
| Empty output directory | Silent failure or fully restricted content | Confirm the configured account (or anonymous access) can view the content directly |
| PDF page order looks wrong | Downloaded filenames don't sort as expected | Inspect the image directory; natural sort handles most numeric patterns but not all |

## License

MIT — see LICENSE.
