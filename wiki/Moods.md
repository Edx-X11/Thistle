# Moods

A mood gives a workspace its own colours, new-tab picture and sound. Open the Thistle button, then **Moods**. Four are included, and the form on that page writes a new one for you. Desktop only.

A mood is a short RBIScript file:

```
// @name Rainy evening
mood.colors(bar: "#101527", tab: "#1c2340", text: "#dfe7fb", accent: "#ff7ac0")
mood.picture(:city, light: "#ffb35c", seed: 11)
mood.sound(:rain, 0.3)

if mood.hour >= 22 { mood.dim(0.3) }

let now = mood.weather("Glasgow")
if now != null and now.sky == "rain" { mood.effect(:rain) }
```

| You can write | What it does |
|---|---|
| `mood.colors(bar:, tab:, text:, accent:, field:, page:)` | Colours, like `"#e7a3ad"`. If the text would be hard to read, Thistle picks a readable colour instead |
| `mood.picture("My photo")` | One of your own pictures on new tabs. Add `on: :bar` to put it behind the toolbar |
| `mood.picture(:city)` | A picture Thistle draws: `:city`, `:glen`, `:sea`, `:stars` or `:grid`, the materials `:wood`, `:leather` and `:metal`, or `:desk`. Change it with `sky:`, `low:`, `land:`, `light:` and `seed:` |
| `mood.sound(:rain, 0.3)` | `:rain`, `:wind`, `:sea`, `:fire`, `:hum`, or the name of a sound you added. The number is the volume, from 0 to 1 |
| `mood.effect(:rain, 0.5)` | Moving `:rain` or `:snow` on new tabs |
| `mood.greeting("Hello")`, `mood.dim(0.3)`, `mood.shortcuts(false)` | Words on new tabs, a darker picture, and hiding the site shortcuts |
| `mood.hour`, `mood.minute`, `mood.month`, `mood.weekday`, `mood.night` | The time where you are |
| `mood.weather("Oban")` | `temp`, `wind`, `day` and `sky`, which is `"clear"`, `"cloud"`, `"fog"`, `"rain"`, `"snow"` or `"storm"`. It's `null` if the weather can't be reached |

## Sharing

Press **Share** to suggest your mood for the [gallery](https://edx-x11.github.io/Thistle/moods.html). GitHub opens with it filled in, and you send it from there. You'll need a GitHub account. In the Patch, share it as RBIScript code and others get a **Try this mood** button. Your own pictures and sounds don't travel with it, so use a drawn one.

To use someone else's, open **Moods**, then **Gallery**.

## Good to know

Moods run again every 15 minutes, so they can follow the hour or the weather. They can't see pages, tabs or files. Pictures and sounds stay on your computer.
