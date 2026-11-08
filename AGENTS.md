# Useful links

Personal link shelf. The remote is https://github.com/Alex0nder/useful-links. Do not deploy it, and do not link it from alexyoung33rd.

- Data: `data/links.js`, one link per line, newest first within a group.
- Fields: `id`, `title`, `url`, `group` (design, ui-code, figma, ai, tools, essays, metrics, fintech), `section`, `types`, `about`, `why`, `related`, `image`.
- Favorites: type `favorite` on important liked links. Nav filter Favorites; search `favorite` also finds them.
- Screenshots: `shots/<id>.webp`, 16:10, top of the page. After adding a file set `"image": "shots/<id>.webp"`. Without an image the card shows the domain as a placeholder.
- Cards: image, title, domain. Two per row, one when the column is narrower than 760px.
- Open: `index.html` directly, or `python3 -m http.server` in this folder.
- No em dash in text.

## Learned User Preferences

- Link batches arrive as raw URL lists: add only URLs not already on the shelf (case-insensitive, trailing slash ignored), report which ones were already there.
- A product site and its GitHub repo are one card: GitHub URL as the card and the site in `related`, or the reverse if a site card already exists.
- Security, OSINT, and cheat-like tools get a one-line high-level description only, no usage or attack steps.
- When serving the shelf for the user, start the server on a free port and leave it running; a stopped server breaks the link they open.

## Learned Workspace Facts

- GitHub card `about`: owner, approximate stars (`~1.9k ⭐`), one-line what it is, license. `why` is one short line on the use.
- New cards go at the start of their group; `image` stays `null` until a screenshot exists.
- Browser bookmarks were imported in bulk: type `bookmark`, `about` is `Bookmark from <folder path>.`, empty `why`, placed after curated cards in each group. Search `bookmark` to find them. Extension backups (Tab Hibernate, Tab Backup) and job links were excluded.
- `index.html` loads `data/links.js` without a version, so stale counts usually mean browser cache (hard reload).
- Remote: `https://github.com/Alex0nder/useful-links.git`. Back up `data/links.js` before bulk edits. Backup copies stay local (`data/links.js.bak-*` is gitignored).
