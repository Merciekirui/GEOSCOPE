# Dashboard hosting

The browser needs three files. From the repository root run these commands in Python 3.12.

```bash
python -m unittest discover -s tests -v
python tools/build_dashboard.py --check
python tools/stage_site.py _site
```

The script requires a fresh or empty output directory. It stages the dashboard and both PDFs, rewrites the local document paths and omits the rest of the project. The HTML contains the summary data needed for all six views. No account, tracking script or live price API is required by the application.

## Optional GitHub Pages deployment

1. Publish this repository with its contents at the root of the main branch. Check the intended audience first. The dashboard, brief and paper show the author’s name.
2. In the repository’s Settings, open Pages and choose GitHub Actions as the build source.
3. Open Actions, choose **Publish GEOSCOPE dashboard** and run the workflow on **main**. It checks the public tables, validates the site output and deploys only the staged web files.
4. Check the successful deployment’s URL, both PDF links and the Kenya comparison before sharing the URL. The workflow is manual so an ordinary push cannot publish a changed study automatically.

Useful section links end in #oil, #news, #models, #spillovers, #markets and #kenya. These select the view. The filters inside a view return to their defaults.

[GitHub Pages documentation](https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages)
