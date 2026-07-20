![Python](https://img.shields.io/badge/python-3.x-blue)
![License](https://img.shields.io/badge/license-MIT-green)
![Platform](https://img.shields.io/badge/platform-linux%20%7C%20macos-lightgrey)
![Built on gallery-dl](https://img.shields.io/badge/built%20on-gallery--dl-orange)


# gdl2pdf

A small tool that downloads all the images from a gallery-style post (like a Facebook album, Reddit thread, or Twitter/X post) and combines them into one PDF, in the correct order.

It's built on top of [gallery-dl](https://github.com/mikf/gallery-dl), which handles the actual downloading. `gdl2pdf` just adds rate limiting and PDF assembly on top.

Useful for saving things like multi-image guides, cheatsheets, or threads that you already have access to, so you can read them offline later.

## What this tool does and doesn't do

`gdl2pdf` only does what you could already do yourself: open a page and save each image one at a time. It doesn't bypass logins, paywalls, or any other access restriction. It only downloads content that's already viewable — either publicly, or by the account you've set it up with.

That said, most sites (including Facebook) don't allow automated downloading in their Terms of Service, even if you're only downloading content slowly and for personal use. Keep that in mind before using this tool, and use it at your own discretion. It's meant for occasional personal use, not large-scale or commercial scraping.

## What you need before installing

- Python 3
- `gallery-dl`
- `Pillow` (used to build the PDF)

Install both Python packages with:

```bash
pip install gallery-dl Pillow --break-system-packages
```

## Installing gdl2pdf

```bash
mkdir -p ~/.config/gdl2pdf
mv gdl2pdf ~/.local/bin/gdl2pdf
chmod +x ~/.local/bin/gdl2pdf
mv gallery-dl.conf ~/.config/gdl2pdf/gallery-dl.conf
```

Then check that `~/.local/bin` is actually part of your PATH, so your shell can find the command:

```bash
echo $PATH | tr ' ' '\n' | grep local/bin
```

If nothing shows up and you're using the fish shell, add it with:

```fish
fish_add_path ~/.local/bin
```

## How to use it

Basic usage — just give it a URL:

```bash
gdl2pdf "<url>"
```

This works with any site that `gallery-dl` supports. That includes Facebook, Reddit, Imgur, and Twitter/X, plus dozens of others — see the [full list of supported sites](https://github.com/mikf/gallery-dl/blob/master/docs/supportedsites.md).

If you want to control the output folder name or the PDF filename yourself:

```bash
gdl2pdf "<url>" -d my_folder -o my_output.pdf
```

### Downloading private or login-only content

You don't need to do anything extra for public posts. But if a post requires you to be logged in to view it, you'll need to give `gdl2pdf` your session cookies so it can access the page the same way your browser does.

1. Install a cookie-export browser extension (for example, "Get cookies.txt LOCALLY").
2. Export cookies **for that one site only** — avoid the "export all cookies" option, since that would include sessions from unrelated sites too.
3. Save the exported file as `~/.config/gdl2pdf/cookies.txt`. `gdl2pdf` will automatically pick it up from there.
4. **Delete this file once you're done using it.** As long as it exists and your session is valid, it gives full access to your account — treat it exactly like a password, and never upload it anywhere or commit it to version control (a `.gitignore` entry is included for this reason).

### A note on Facebook links specifically

Some Facebook link formats — share links (`facebook.com/share/p/...`) and group links containing `multi_permalinks=` — aren't understood directly by `gallery-dl`. `gdl2pdf` automatically converts these into the format it needs:

```
https://www.facebook.com/groups/<group_id>/permalink/<post_id>/
```

If this automatic conversion fails for some reason, open the link in your browser first, copy the resulting permalink URL, and pass that to `gdl2pdf` instead.

## How it works, step by step

1. If needed, it converts the URL into a format `gallery-dl` understands (currently handles Facebook share-links and multi-permalink links).
2. It tries to read the page title, to use as the output filename.
3. It runs `gallery-dl` to download the images, using the rate-limiting settings from your config file.
4. It sorts the downloaded images in the correct order and combines them into a single PDF using Pillow.

## Configuration file

Located at `~/.config/gdl2pdf/gallery-dl.conf`:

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

If a site starts rate-limiting you or showing "are you human" verification pages, try increasing the `sleep` values — this slows the tool down but makes it look less automated.

## Current limitations

- If a site interrupts the download with a captcha or login check, the run will fail and you'll need to start it again manually — there's no automatic way to solve these.
- Filenames are guessed from the page title, which depends on how each site structures its HTML. If that fails, a generic filename is used instead.
- If any downloaded file turns out to be corrupted or unreadable, it's skipped and reported — it won't stop the rest of the PDF from being built.

## Troubleshooting

| What you see | Likely cause | What to do |
|---|---|---|
| `Unsupported URL` | The URL's format isn't recognized by gallery-dl | Use a direct permalink-style URL — see the Facebook section above |
| gallery-dl exits with an error | Cookies expired or missing, you're being rate-limited, or the link is dead | Re-export your cookies if needed, and check that the content still opens normally in your browser |
| Output folder is empty | The download silently failed, or the content is fully restricted | Confirm the account you configured (or the public, if none) can actually view the content |
| Pages in the PDF are in the wrong order | Downloaded filenames didn't sort the way expected | Check the image folder directly — natural sorting handles most numbering styles, but not all of them |

## License

MIT — see LICENSE file.
