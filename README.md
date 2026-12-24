# Real Tech Fix Lab video hub

A small website that gives every video on the channel its own page, so search engines have something to index. It runs once a day by itself.

1. Reads new videos from the public channel feed (no YouTube login).
2. Builds a page per video: embedded player, short text, VideoObject data, video sitemap, RSS.
3. Publishes to GitHub Pages.
4. Tells Bing, Yandex, Naver, Seznam and Yep through IndexNow, only about pages that changed.

Google does not take part in IndexNow. Add the site once in Google Search Console and submit `sitemap.xml`.

## One-time setup
1. Create a **public** GitHub repository named `<your-username>.github.io` and put these files in it.
2. Settings > Pages > Source: **GitHub Actions**.
3. Actions > Publish video hub > **Run workflow**.

## Good to know
- Only titles about BYD, EVs or charging are published. Edit `only_if_title_matches` or `exclude_ids` in `config.json`.
- To improve a page, add a `guide` list to that video in `videos.json`.
- If the RSS feed is down, the build uses the official YouTube Data API, when a repository secret named `YT_API_KEY` exists. If both fail, the site keeps its current videos.
