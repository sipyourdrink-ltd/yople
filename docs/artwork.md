# Yople illustrations

The two plates adapt drawings by John Tenniel for Lewis Carroll’s *Alice’s Adventures in Wonderland*. The new spot colors and meeting board are Yople additions.

| Plate | Scene and placement | Reference in the supplied scan |
| --- | --- | --- |
| [The briefing](../static/illustrations/the-briefing.svg) | On the home page the Mouse shows Alice and the birds how two inputs lead to one result. The board borrows the fork from the [Yople mark](../static/favicon.svg). | Chapter III, *A Caucus-Race and a Long Tale*. PDF page 20, image object 72, 529 × 402. |
| [The procedure](../static/illustrations/the-procedure.svg) | On the SOP directory three gardeners paint the roses. The unpainted flower marks work still to do. | Chapter VIII, *The Queen’s Croquet-Ground*. PDF page 38, image object 144, 328 × 443. |

Both drawings were traced from the grayscale plates of `Alice(1).pdf` with Potrace. The corresponding illustrations in `alice-in-wonderland(1).pdf` are on PDF pages 16 and 47. The books and page text are not included.

The checked-in SVGs are the source assets. Each uses a transparent background, dark ink and a separate group of hand-drawn vector details. The SVG title and description travel with the file. The site supplies alternative text and intrinsic dimensions in HTML. It loads the home page image eagerly and the SOP image lazily. No remote assets, scripts or font files are required for either drawing.

When changing the illustrations, run `npm run build` and `npm test` to check the published paths. Check `/` and `/sops` with narrow and wide viewports. Keep the prompt controls near the top of the page and the navigation clear of the illustrations.
