# Media Center Open Specs

Protocols, data structures, APIs and key bindings for Windows Media Center and its extenders, as a static site for GitHub Pages.

## Changing something

| Folder | What |
|---|---|
| `src/pages` | the pages, in Markdown |
| `src/data` | the big tables: key bindings, command codes, capabilities, RRSP2 messages |
| `assets/site.css`, `assets/site.js` | looks, search and filters |
| `build.mjs` | makes everything else |

    node build.mjs

It needs Node 18 or later and no packages. It fails if a link inside the site is broken. The `.html` files, `data/` and
`assets/search-index.js` are made by it, so don't edit those; commit them along with the source.

A page starts with `title`, `desc`, `section` and `order`, and is in the menu as soon as it exists. Besides ordinary Markdown there is:

| Write | For |
|---|---|
| `{ms}` `{obs}` `{meta}` `{inf}` `{open}` `{live}` `{design}` | the label that says how something is known |
| `[[Ctrl+Shift+P]]` | keys |
| `> [!note]`, `> [!warn]` | a box |
| `{{shortcuts}}` | a table made from `src/data` |
| `/protocols/ms-dslr.html#tags` | a link inside the site, always from the root |

## Publishing

Push it to a repository and choose *Settings, Pages, Deploy from a branch*, `main`, `/ (root)`. In `build.mjs`, set `site.repo` to the
repository's address for the "Edit this page" links. If the site won't be at the root of its address (`name.github.io/something/`),
also set `site.base` to `/something/`, which only the 404 page needs.

Not affiliated with Microsoft. See [Sources and licence](src/pages/about.md).
