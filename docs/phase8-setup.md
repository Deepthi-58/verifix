# Phase 8 on Windows (Command Prompt), step by step

Use **Command Prompt (cmd)** and run one line at a time. Everything is free.

## Step 1. Copy the new files into your project

```cmd
mkdir C:\Users\LENOVO\Downloads\phase8-final
tar -xf C:\Users\LENOVO\Downloads\verifix-phase8-final.zip -C C:\Users\LENOVO\Downloads\phase8-final
xcopy C:\Users\LENOVO\Downloads\phase8-final\verifix C:\Users\LENOVO\Downloads\verifix-phase1\verifix /E /Y
del C:\Users\LENOVO\Downloads\verifix-phase1\verifix\site\static\fonts\archivo*
```

The last line deletes a font that only the first design used. "Could Not Find" is fine: then it was not there.

`progress-notes.md`, `learning-log.md` and your `results` folder are not in the zip, so they are safe.

## Step 2. Look at the site on your computer

```cmd
cd C:\Users\LENOVO\Downloads\verifix-phase1\verifix
.venv\Scripts\activate
python site\build.py --serve
```

Open http://localhost:8000/verifix/ and click around. Press Ctrl+C in Command Prompt to stop.
Try the page **Try it** too: choose an example and press **Check it**. The first check takes a few seconds and needs the internet.
To see the phone version, press F12 in Chrome, then Ctrl+Shift+M.

## Step 3. Change your contact details (optional)

```cmd
notepad site\site.toml
```

Your name, email and GitHub are already filled in. Write only what anyone on the internet may see. An empty line (`""`) does not appear on the site.

| Line | Example |
| --- | --- |
| `author` | `"Your Name"` |
| `email` | `"you@example.com"` |
| `phone` | `"+91 98765 43210"` |
| `linkedin` | `"https://www.linkedin.com/in/your-name"` |
| `github` | `"https://github.com/your-name"` |
| `form_key` | the key from step 4 |

## Step 4. Turn on the contact form (optional)

1. Open https://web3forms.com and enter the email address that should get the messages.
2. You get an access key by email. Put it in `form_key` in `site\site.toml`.

It is free for 250 messages a month. This key may be public. Your Groq key may not: that one stays in `.env`.

Then check everything, and look at the Contact page once more:

```cmd
pytest tests\test_site.py
python site\build.py --serve
```

The tests should say **22 passed**. Send yourself a message with the form.

## Step 5. Turn on GitHub Pages (once, before the push)

Sign in to GitHub as the owner of the repo, Deepthi-58. Open https://github.com/Deepthi-58/verifix/settings/pages and, under
**Build and deployment**, set **Source** to **GitHub Actions**. There is no save button.

## Step 6. Publish

The first line adds the Phase 8 lessons to your learning log, and does nothing if you already did that.

```cmd
if exist docs\phase8-learning.md (type docs\phase8-learning.md >> docs\learning-log.md && del docs\phase8-learning.md)
git add .
git status
```

Look at the list: **`.env` must not be in it**, because your repo is public. Then:

```cmd
git commit -m "Phase 8: website, blog post and demo video"
git push
```

Open the **Actions** tab. When the run called **site** is green, your site is live at
**https://deepthi-58.github.io/verifix/**

## Step 7. Check the live site on your phone

Open the site on your phone. Try the menu, tap your email address, and open
https://deepthi-58.github.io/verifix/wrong to see the "no page here" page.

## If something goes wrong

| You see | Do this |
| --- | --- |
| `Get Pages site failed` or `Creating Pages deployment failed` in Actions | do step 5, then open the failed run and press **Re-run failed jobs** |
| The check **Broken links** is red | it names the link. If the link works in your browser, the other website was down: press **Re-run failed jobs** |
| `Invalid value` or `Expected` when building | a quote mark is missing in `site\site.toml` |
| `the description has ... characters` | each page needs a description of 150 to 160 characters. It is at the top of the file in `site\pages` |
| `Port 8000` is in use | `python site\build.py --serve --port 8080` |
