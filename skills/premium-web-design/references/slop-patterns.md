# Slop patterns

The patterns that make a page read as AI-generated, and what to do instead. The checker in `scripts/slop_check.py` detects most of the ones marked with a rule id.

## Visual

| Pattern | Rule | Do instead |
|---|---|---|
| Purple, violet or pink gradients on backgrounds and buttons | `ai-gradient` | One brand hue, flat surfaces, light from a single soft radial glow |
| Gradient-filled headline text | `gradient-text` | Solid type; weight, size and tracking create emphasis |
| Floating blurred color blobs behind the hero | `blur-blob` | Grain, one light source, a real visual or nothing |
| Every surface a `rounded-2xl` card with a large shadow | `soft-cards` | One radius language, hairline borders, spacing as structure |
| Backdrop blur on most elements | `glass-overload` | Glass for a single floating layer, usually the nav |
| Every card scales or lifts on hover | `hover-lift` | Hover changes color or reveals detail; motion only where it informs |
| Looping bounce, ping or pulse decorations | `decor-animation` | Entrance motion once, interaction feedback, nothing looping |
| Everything centered | `centered-everything` | A grid, left alignment, deliberate asymmetry |
| Tailwind indigo or blue 600 as the brand color | `default-accent` | A color with a reason: the logo, the product, the photography |
| Only Inter, Roboto or Poppins with default settings | `default-fonts` | A display face with character, tuned tracking and scale |
| Emoji as icons or bullets (🚀 ✨ ⚡ ✅) | `emoji` | A single icon set, numerals, small labels, or no icons |
| Tilted dashboard screenshot in the hero | | Show the product honestly and large, or show the outcome |
| Isometric 3D people and abstract illustrations | | Real photography, typography, or a generated shader made for the brand |
| Three equal feature cards with icon, title and two lines | | Fewer, bigger statements; a list; a single strong image |
| Neon glow borders on dark cards | | A 1 px hairline with a subtle inner highlight |

## Structure

| Pattern | Rule | Do instead |
|---|---|---|
| Features, How it works, Testimonials, Pricing, FAQ in a row | `template-sections` | Order sections by the story of this product or person |
| Eyebrow pill + centered H2 + grey subtitle on every section | | Vary section openings; let some sections start with an image or a number |
| "Get Started" next to "Learn More" | `cta-pair` | One button named after the real action: "Book a call", "Read the docs", "Listen" |
| Logo wall of companies that never used the product | `fake-proof` | Real clients only, or no logo wall |
| "10,000+ happy customers", "99.9% uptime", five-star rows | `fake-proof` | Real numbers with context, or leave them out |
| Lorem ipsum, picsum images, John Doe | `placeholder` | Real content; ask for it if it is missing |

## Copy

The checker flags common phrases (`cliche`) in English and Turkish. Rewrite them into something only this product or person could say.

| Slop | Better |
|---|---|
| Unlock the power of seamless collaboration | Comments, tasks and files in the same thread |
| Elevate your brand with cutting-edge solutions | We design packaging for coffee roasters |
| Take your workflow to the next level | Deploys in 40 seconds instead of 6 minutes |
| Empowering teams to build the future | A notebook for data teams who hate notebooks |
| Your all-in-one platform for everything | Invoices, payroll and taxes for freelancers in Türkiye |
| Geleceği şekillendiren yenilikçi çözümler | Kuaförler için randevu ve kasa programı |
| Dijital dönüşümünüzde yanınızdayız | Eski Excel tablolarınızı tek bir panele taşıyoruz |
| Kusursuz bir deneyim için tasarlandı | Üç tıkta sipariş, kurye yolda |
| İşinizi bir üst seviyeye taşıyın | Siparişleri WhatsApp'tan değil panelden alın |

Guidelines:

- Say who it is for and what it does in the first screen, in plain words.
- Prefer numbers that are true and specific ("since 2021", "38 projects", "17 years old") over round marketing numbers.
- Short sentences. One idea per sentence.
- A personal site can be lowercase and dry. A luxury site can be terse. Neither should sound like a press release.
- Button labels are verbs about the real next step.
