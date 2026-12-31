# Page scripts

Open the Thistle button, then **Page scripts**, and press **New script**.

```rbis
// @name   Louder headings
// @match  *://*.example.com/*

page.each("h1") { |h|
    h.text = h.text.upper()
}
page.key("alt+t") { page.scroll_to(0) }
```

## The header

| Line | Meaning |
|---|---|
| `// @name` | What it's called. Needed. |
| `// @match` | Pages it runs on, like `*://*.example.com/*`. Needed, and there can be several. |
| `// @exclude` | Pages to skip. |
| `// @net` | Sites `http` may talk to, like `api.example.com` or `*.example.com`. |
| `// @run start` | Run before the page is built, not after. |

## page

| Use | What it does |
|---|---|
| `page.url`, `.host`, `.path`, `.title`, `.selection`, `.dark` | About the page |
| `page.find("css")`, `page.all("css")` | The first match or null; every match |
| `page.each("css") { \|el\| }` | Every match now, and each one that appears later |
| `page.wait("css", 5.sec)` | Waits for it to appear |
| `page.css({p: {font_size: "18px"}})` | Adds styles. `page.css('p { color: red }')` works too: use single quotes, because `{ }` inserts a value in double ones. |
| `page.on(:click, "css") { \|e\| }` | Events. `e.target`, `e.key`, `e.prevent()` |
| `page.key("ctrl+shift+k") { }` | A shortcut |
| `page.toast("Hi")` | A small message |
| `page.grab(".item", {name: "h3", link: "a@href"})` | A list from the page, from 0.1.8. See below |
| `page.csv(list)`, `page.markdown` | That list as spreadsheet text; the page as Markdown |

## Grabbing a list, from 0.1.8

Say what each item is, then where its parts are. `@name` at the end reads an attribute, so `a@href` is a link's address. A part that isn't there is null.

```rbis
// @name   Copy the prices
// @match  *://*.example.com/*

page.key("alt+g") {
    let list = page.grab(".product", {name: "h3", price: ".price", link: "a@href"})
    clipboard.copy(page.csv(list))
    page.toast("Copied. Paste it into a spreadsheet.")
}
```

## Elements

`text`, `value`, `checked`, `href`, `src`, `tag`, `id`, `classes`, `parent`, `children`, `visible`, and `find`, `all`, `closest`, `attr`, `style`, `add_class`, `remove_class`, `toggle_class`, `has_class`, `hide`, `show`, `remove`, `click`, `focus`, `scroll_to`, `on`, and `add("button", "Press me", class: "x", at: :start)`.

## The rest

- `store.get("key", default)`, `store.set("key", value)`, `store.remove`, `store.keys()`: kept for each script
- `http.get(url)`, `.post(url, body)`: then `.status`, `.text`, `.json()`. Sends no cookies.
- `clipboard.copy("text")`: right after a click or key press
- `json`, `math`, `sleep`, `after 5.sec => ...`, `spawn` and `await`

## How it differs from rbis

It's the same language, checked against `rbis` on every change, without the parts that need a computer rather than a page: shell commands, `fs`, `sys`, `pkg`, Java, native code, channels, coroutines, `behavior`, `view`, `dialect`, exact decimals and imports of other files. Using one gives an error that says so. `private` is accepted but not enforced.

## Safety

Scripts can't see passwords or card fields through Thistle, run JavaScript, or add scripts and frames. A script **can** read and change the pages it matches, and could leak what it reads by adding an image or a link. Only turn on scripts you've read or trust.
