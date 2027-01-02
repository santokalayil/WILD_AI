# The Spark Mark: Choosing an Icon for an AI Chat

> Sources: Google Design, AI sparkle icon research; masuderrahaman.com, AI startup logo design; secondeight.net, AI company logo design; iconhub.com, AI icons; jakaria.design, AI startup branding (all search excerpts, read 2027-01-02)
> Raw: [AI icon conventions: search excerpts](../../raw/agent-building/2027-01-02-ai-icon-conventions-search.md); [ask-ui layout and spark measurements](../../raw/agent-building/2027-01-02-ask-ui-layout-and-spark-measurements.md)
> Updated: 2027-01-02

## Overview
The empty chat of ask-ui showed a glowing ball above "What shall we look at?". We replaced it with a spark (a big four-point star and a small one, violet to blue), and used the same spark for the small mark beside the page title and for the round chat-list button on a phone. The owner chose it from eight very different marks. The search said a lone sparkle is a very common "AI feature" sign, and the spark's colours are close to a well-known AI logo, so a client's build should change them.

## What the research says
These are excerpts, not the full pages.
- **The sparkle is a convention.** One designer's guide calls it a convention for the interface: The sparkle is a user-interface convention, and a brand that puts it in its logo looks like a button in someone else's product. Google's own design research on its sparkle says "Ubiquity leads to a lack of specificity".
- **The other choices are common too.** The guides name the brain, the node graph, the swirling hexagon and the glowing gradient as equally common, and one says "Many AI logos now look alike." An icon site lists sparkles, chips, robots, brains and neural networks as the usual set.
- **Four-point stars.** One guide says "Four pointed stars, alone or in a small group, used to mean AI inside a product."
- **Advice.** "Test it at 16 pixels, as an app icon and in motion before launch." Another: "Use one AI symbol across your product so people learn it".
- **So:** a plain sparkle says "this uses AI" and little else, and a brain or a robot alone is just as common. A mark gets more of its own when the spark is part of a shape of its own.

## What we tried
- **Eight marks.** A sheet of eight very different marks: the glowing ball (what the page had), a spark, an ensō (a painted ink circle), a torii gate, a wave pattern, a cherry blossom, a mountain with a red sun, and an abstract cube. The owner liked the spark.
- **The Gemini question.** The spark is a four-point star with curved sides in a blue-violet gradient with a small companion star, which is close to Gemini's mark. We said so plainly; we did not read Google's brand rules and this is not legal advice.
- **Four sparks that do not look like it.** A six-petal flower, an eight-point star, a soft five-point star and a compass star. Each had a catch: the flower stops feeling like a sparkle, the eight-point star can look like a sale sticker, a yellow star usually means "favourite", and the compass star (our pick) is angular and two-tone. The owner liked none and kept the original spark.
- **Ideas with an intelligence image on top.** The spark inside a brain, a robot with spark eyes, a circuit spark, the spark on a chip, and the spark in a chat bubble. Our pick was the robot, or the chip for a serious tone. The owner chose to keep the basic spark for now.

## Where it is used
- **Above the heading.** A small inline picture, 84 px, with its own gradient.
- **Beside the page title (22 px) and in the phone's chat-list button (20 px).** One shared mask, defined once as a CSS variable and painted with the same gradient. The dot beside the title is hidden on a phone, where the button carries the mark.
- **Two copies of the shape.** The inline picture and the mask hold the same two paths; a test checks the mask copy.

## Things that bit us
- **Hidden chats and gradients.** Every chat draws its own empty-chat heading, and chats that are not open are hidden. A gradient defined in a picture that is not displayed may not be used by other pictures that point at it, so each copy of the spark defines its own gradient with its own id (React's `useId`, with the colons removed). We checked that the spark draws in the first chat and in a new one.
- **Drawing them.** We drew the sparks and the ideas by writing SVG and importing it into OpenPencil; see [OpenPencil](../design-tools/openpencil.md).

## Limits
- The colours are still close to a well-known AI logo; a client build should change them.
- We checked the mark at 20 to 22 px, not at the 16 px the guides advise.
- We did not read Google's brand rules.

## See Also
- [ask-ui: A Side Rail for Wide Screens and a Settings Tab](ask-ui-side-rail-and-settings.md)
- [The ask-* Stack: Decisions and Reasons](ask-stack-decisions.md)
- [OpenPencil: Open-Source Design Editor That Agents Can Drive](../design-tools/openpencil.md)
