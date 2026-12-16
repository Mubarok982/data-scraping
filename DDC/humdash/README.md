# HumDash

A free admin dashboard template built with [Hummingbird](https://hbui.dev) and [Tailwind CSS](https://tailwindcss.com). Plain HTML, powered by Vite.

## Features

- **Dashboard page** with stat cards, a sales chart ([ECharts](https://echarts.apache.org)) and a deals table.
- **Responsive layout:** the sidebar turns into an offcanvas menu on small screens.
- **Light and dark mode** with a toggle that follows the system preference and remembers the user's choice. The chart updates its colors with the theme.
- **100% Hummingbird styling:** colors, typography and components come from Hummingbird, so you can switch to any [prebuilt theme](https://hbui.dev/docs/customize/theming) or your own colors.
- **Plain HTML output:** the built `dist/` folder opens straight from disk and works on any static host.

## Quick start

### Use the ready-made HTML

No install needed. Open `dist/index.html` in your browser, or upload the `dist/` folder to any static host.

### Customize and rebuild

Requires **Node.js 20.19+** and [pnpm](https://pnpm.io).

```bash
pnpm install
pnpm dev          # http://localhost:3000
```

| Command        | What it does                                              |
| -------------- | --------------------------------------------------------- |
| `pnpm dev`     | Start the dev server with live reload                     |
| `pnpm build`   | Build static HTML, CSS and JS into `dist/`                |
| `pnpm preview` | Serve the production build locally                        |
| `pnpm zip`     | Build, then package source + `dist/` into `release/*.zip` |
| `pnpm format`  | Format the JS, CSS, JSON and Markdown files               |

## Folder structure

```
humdash/
├── index.html                 # Dashboard page
├── src/
│   ├── partials/              # Layout, sidebar, topbar, stat card, month select
│   │   └── icons/             # Lucide icons as partials: {{> icons/bell}}
│   ├── data/site.json         # Brand, user, navigation, stats and table data
│   ├── css/style.css          # Tailwind + Hummingbird
│   ├── js/main.js             # Hummingbird JS, light/dark mode
│   └── js/dashboard.js        # Sales chart
├── public/                    # Copied as-is (favicon, images)
├── build/
│   ├── html-kit.js            # Vite plugin: Handlebars partials + site data
│   ├── classic-scripts.js     # Lets dist/ open straight from disk (file://)
│   └── zip.js                 # Packages the release zip (pnpm zip)
└── vite.config.js
```

Pages are plain HTML with a few [Handlebars](https://handlebarsjs.com) tags, rendered at build time. To add a page, create an `.html` file in the project root using the layout:

```hbs
{{#> layout page="products" title="Products"}}
  <h1 class="mb-6 text-3xl font-bold">Products</h1>
{{/layout}}
```

Then link it in `nav` in `src/data/site.json` with `"page": "products"` and `"href": "products.html"`.

## Customizing

- **Theme:** import a prebuilt theme or override tokens in `src/css/style.css`. See [Theming](https://hbui.dev/docs/customize/theming).
- **Font:** change `--font-sans` in `src/css/style.css` and the Google Fonts link in `src/partials/head.hbs`.
- **Icons:** add any [Lucide](https://lucide.dev) SVG to `src/partials/icons/` and use it by file name.

## Credits

- [Hummingbird](https://hbui.dev), [Tailwind CSS](https://tailwindcss.com), [Vite](https://vite.dev), [Handlebars](https://handlebarsjs.com)
- [ECharts](https://echarts.apache.org) (Apache 2.0), [Lucide](https://lucide.dev) icons (ISC)
- Crafted by [ThemeWagon](https://themewagon.com)

## License

Released under the [MIT License](LICENSE).
