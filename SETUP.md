# Reading – setup (about 10 minutes, on your laptop)

## 1. Make the repo
1. github.com → **+ → New repository** → name it `reading` → **Public** → Create.
2. **uploading an existing file** → drag in everything from this zip
   (`index.html`, `settings.html`, `config.json`, the `data` and `scripts` folders).
3. The hidden `.github` folder may not upload by dragging. If it's missing, do
   **Add file → Create new file**, name it `.github/workflows/update.yml`, paste the
   contents of `update.yml` from the zip, and Commit.

## 2. Turn on the website
Repo **Settings → Pages** → Branch `main`, folder `/ (root)` → Save.
Your address: `https://YOURNAME.github.io/reading/`

## 3. Make a token for the settings page
1. GitHub → your picture → **Settings → Developer settings → Personal access tokens →
   Fine-grained tokens → Generate new token**.
2. Repository access: **Only select repositories** → `reading`.
3. Permissions → Repository permissions: **Contents: Read and write**, **Actions: Read and write**.
4. Generate and copy it.

## 4. Add your writers
Open `https://YOURNAME.github.io/reading/settings.html` on your laptop, paste the token,
add your Substack and Medium writers, press **Save**. After a minute or two the posts
appear on `https://YOURNAME.github.io/reading/` – on your laptop and phone.

Tip – get all your Substack subscriptions at once: on substack.com (logged in) press
F12 → Console and run:

    fetch('/api/v1/subscriptions').then(r=>r.json()).then(d=>console.log((d.publications||[]).map(p=>p.custom_domain?'https://'+p.custom_domain:'https://'+p.subdomain+'.substack.com').join('\n')))

Paste the list it prints into the Writers box.

## Paid Substacks (optional)
In the publication's settings on Substack, copy your **private RSS feed** link. In your repo:
**Settings → Secrets and variables → Actions → New repository secret**, name `PRIVATE_FEEDS`,
paste the links (one per line). The site shows only the title, a short preview and a link.

## Good to know
- The feed refreshes every hour, and right after you save settings.
- Because the repo is public, the list of writers you follow (config.json) is visible to
  anyone who looks at the repo. Your token and private feed links are not.
- If a writer shows up under "errors" in data/feed.json, the link is probably wrong.
