"""
Inkspire Weekly Blog Post Generator
Uses Google Gemini free tier (aistudio.google.com) — no credit card needed.
"""

import os
import re
import time
import json
import random
import datetime
import requests
from google import genai
from google.genai import errors as genai_errors

client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])

# Google rotates model availability often. Lite variants carry far less traffic,
# so they are tried first — a 404 means retired, a 503 means overloaded.
MODEL_CHAIN = [
    "gemini-3.5-flash-lite",
    "gemini-3.1-flash-lite",
    "gemini-3.6-flash",
    "gemini-3.8-flash",
]


def generate_with_retry(prompt, retries=3, delay=20):
    last_error = None
    for model_name in MODEL_CHAIN:
        for attempt in range(retries):
            try:
                response = client.models.generate_content(model=model_name, contents=prompt)
                print(f"Generated using {model_name}")
                return response.text
            except genai_errors.ClientError as e:
                print(f"{model_name} unavailable ({e.code}) — trying next model")
                last_error = e
                break
            except genai_errors.ServerError as e:
                last_error = e
                if attempt < retries - 1:
                    print(f"{model_name} busy, retry {attempt + 1}/{retries} in {delay}s...")
                    time.sleep(delay)
                else:
                    print(f"{model_name} still busy — trying next model")

    print("\nAll models failed. Models visible to this API key:")
    for m in client.models.list():
        print(f"  {m.name}")
    raise last_error

AFFILIATE_TAG = "inkspiretatto-20"

TOPIC_POOL = [
    # (title, slug, article_tag, read_time, category, hero_image, hero_alt)
    #
    # Six of the images this pool originally carried had silently become
    # photographs of something else -- the Japanese guide's hero was a plate of
    # fish and chips -- while still returning HTTP 200. Every URL below has now
    # been opened and looked at. Do not add one you have not viewed.
    ("Tattoo Placement Guide: Best Spots for Your First Tattoo", "placement-guide", "Placement", "7 min", "Beginner Guide",
     "https://images.unsplash.com/photo-1542727365-19732a80dcfd?auto=format&fit=crop&w=1400&q=80", "fine line tattoo on a forearm"),
    ("Watercolour Tattoos: Everything You Need to Know", "watercolour-tattoos", "Style Guide", "8 min", "Inspiration",
     "https://images.unsplash.com/photo-1611501275019-9b5cda994e8d?auto=format&fit=crop&w=1400&q=80", "watercolour tattoo art"),
    ("Traditional vs Neo-Traditional Tattoos: What's the Difference?", "traditional-vs-neo-traditional", "Style Guide", "6 min", "Style Deep-Dive",
     "https://images.unsplash.com/photo-1608270788029-458f9705a0b9?auto=format&fit=crop&w=1400&q=80", "small script tattoos along a forearm"),
    ("How Much Does a Tattoo Cost? 2025 Pricing Guide", "tattoo-cost-guide", "Advice", "5 min", "Budgeting",
     "https://live.staticflickr.com/7548/16058781110_029032b185_b.jpg", "tattoo artist wiping a detailed black and grey piece mid-session"),
    ("Tattoo Ink Colours: Which Last Longest and Why", "tattoo-ink-colours", "Education", "7 min", "Ink & Colour",
     "https://images.unsplash.com/photo-1562379825-415aea84ebcf?auto=format&fit=crop&w=1400&q=80", "colourful tattoo ink"),
    ("Geometric Tattoos: Style Guide and Artist Tips", "geometric-tattoos", "Style Guide", "8 min", "Design",
     "https://images.unsplash.com/photo-1594812332797-bec39ee15b47?auto=format&fit=crop&w=1400&q=80", "geometric back tattoo"),
    ("Japanese Tattoo Style: History, Meanings and Modern Takes", "japanese-tattoo-guide", "Style Guide", "10 min", "Cultural Guide",
     "https://images.unsplash.com/photo-1568515045052-f9a854d70bfd?auto=format&fit=crop&w=1400&q=80", "detailed ornamental sleeve"),
    ("Tattoo Touch-Ups: When, Why, and How Much They Cost", "tattoo-touch-up-guide", "Aftercare", "6 min", "Maintenance",
     "https://live.staticflickr.com/7548/16058781110_029032b185_b.jpg", "artist reworking a tattoo"),
    ("Small Tattoo Ideas That Actually Age Well", "small-tattoo-ideas", "Inspiration", "7 min", "Ideas",
     "https://images.unsplash.com/photo-1542727365-19732a80dcfd?auto=format&fit=crop&w=1400&q=80", "small fine-line botanical band around a wrist"),
    ("Blackwork Tattoos: The Ultimate Bold Style Guide", "blackwork-tattoo-guide", "Style Guide", "9 min", "Bold Styles",
     "https://images.unsplash.com/photo-1552627019-947c3789ffb5?auto=format&fit=crop&w=1400&q=80", "black and grey tattoo work"),
    ("Does Getting a Tattoo Hurt? Pain Chart by Body Part", "tattoo-pain-chart", "Advice", "7 min", "First Timers",
     "https://images.unsplash.com/photo-1565058379802-bbe93b2f703a?auto=format&fit=crop&w=1400&q=80", "person getting tattooed"),
    ("How to Prepare for Your First Tattoo Appointment", "first-tattoo-prep", "Advice", "6 min", "First Timers",
     "https://live.staticflickr.com/65535/52664878201_c4175f047d_b.jpg", "tattooed person waiting"),
    ("Tattoo Removal and Cover-Ups: What Your Options Are", "tattoo-coverup-removal", "Education", "8 min", "Fixing Mistakes",
     "https://live.staticflickr.com/65535/52302686837_bddd4d7f59_b.jpg", "dense colourful leg tattoos"),
    ("Matching Tattoos: Ideas for Couples, Friends and Family", "matching-tattoos", "Inspiration", "6 min", "Ideas",
     "https://images.unsplash.com/photo-1701269395744-32e3c1d11645?auto=format&fit=crop&w=1400&q=80", "tattooed person portrait"),
    ("Sleeve Tattoos: Planning a Full Arm That Works Together", "sleeve-tattoo-guide", "Style Guide", "10 min", "Big Pieces",
     "https://images.unsplash.com/photo-1568515045052-f9a854d70bfd?auto=format&fit=crop&w=1400&q=80", "full tattoo sleeve in progress"),
    ("Script and Lettering Tattoos: Fonts, Placement and Mistakes", "script-tattoo-guide", "Style Guide", "7 min", "Lettering",
     "https://images.unsplash.com/photo-1608270788029-458f9705a0b9?auto=format&fit=crop&w=1400&q=80", "lettering tattoo on a forearm"),

    # --- Added 2026-12-11. The pool had six topics left, about six weeks.
    #
    # These six lean towards queries someone types when they are close to
    # spending money, because the site earns from Amazon links and most of the
    # existing guides are pure information.
    #
    # THE IMAGES ARE DELIBERATELY REPEATED. The rule in CLAUDE.md is never to
    # add a photo nobody has looked at, and these three are the only ones
    # verified by eye. A correct repeated photo beats a unique unverified one:
    # this pool once illustrated the Japanese guide with a plate of fish and
    # chips, at HTTP 200. Swap in unique photos as you view them, one at a time.
    ("Tattoo Numbing Cream: Does It Work, and Should You Use It?", "tattoo-numbing-cream", "Advice", "7 min", "First Timers",
     "https://images.unsplash.com/photo-1565058379802-bbe93b2f703a?auto=format&fit=crop&w=1400&q=80", "tattoo artist outlining a forearm piece in a studio"),
    ("Tattoo Aftercare Products: What You Actually Need", "tattoo-aftercare-products", "Aftercare", "8 min", "Maintenance",
     "https://live.staticflickr.com/7548/16058781110_029032b185_b.jpg", "tattoo artist reworking an existing forearm piece"),
    ("Tattoo Healing Stages: What to Expect Week by Week", "tattoo-healing-stages", "Aftercare", "8 min", "Maintenance",
     "https://images.unsplash.com/photo-1552627019-947c3789ffb5?auto=format&fit=crop&w=1400&q=80", "black and grey tattoo work on an arm"),
    ("Sun and Tattoos: How to Stop Your Ink Fading", "tattoo-sun-protection", "Aftercare", "7 min", "Maintenance",
     "https://images.unsplash.com/photo-1565058379802-bbe93b2f703a?auto=format&fit=crop&w=1400&q=80", "tattoo artist outlining a forearm piece in a studio"),
    ("How to Choose a Tattoo Design You Will Not Regret", "choosing-a-tattoo-design", "Advice", "8 min", "First Timers",
     "https://images.unsplash.com/photo-1552627019-947c3789ffb5?auto=format&fit=crop&w=1400&q=80", "black and grey tattoo work on an arm"),
    ("Tattoo Tipping: How Much to Tip and When", "tattoo-tipping-guide", "Advice", "5 min", "Budgeting",
     "https://live.staticflickr.com/7548/16058781110_029032b185_b.jpg", "tattoo artist reworking an existing forearm piece"),
]

AMAZON_PRODUCTS = [
    {"name": "Hustle Butter Deluxe", "query": "hustle+butter+tattoo+aftercare",
     "img": "https://images.pexels.com/photos/18748260/pexels-photo-18748260.jpeg?auto=compress&cs=tinysrgb&w=200",
     "desc": "The professional standard vegan aftercare balm."},
    {"name": "Saniderm Healing Bandage", "query": "saniderm+tattoo+bandage",
     "img": "https://images.pexels.com/photos/5721552/pexels-photo-5721552.jpeg?auto=compress&cs=tinysrgb&w=200",
     "desc": "Second-skin film for the critical healing phase."},
    {"name": "Tattoo Sunscreen SPF 50", "query": "tattoo+sunscreen+spf+50",
     "img": "https://images.pexels.com/photos/16615433/pexels-photo-16615433.jpeg?auto=compress&cs=tinysrgb&w=200",
     "desc": "UV protection formulated for tattooed skin."},
    {"name": "Tattoo Goo Aftercare Lotion", "query": "tattoo+goo+aftercare+lotion",
     "img": "https://images.pexels.com/photos/9775222/pexels-photo-9775222.jpeg?auto=compress&cs=tinysrgb&w=200",
     "desc": "Long-term moisturiser to keep ink vibrant."},
]


def image_is_portrait(url):
    """True if the image is taller than it is wide.

    Article heroes are cropped to 21:9 by .article-hero in style.css, so a
    portrait photo shows only about a third of its height, through the middle.
    Two pool images were 819x1024; one rendered as a headless torso shot on a
    live page. Reading the file header costs a few KB, not the whole image.
    """
    try:
        response = requests.get(url, timeout=15, stream=True)
        if response.status_code != 200:
            return False
        head = response.raw.read(65536, decode_content=True)
        response.close()
    except Exception:
        return False

    if head[1:4] == b"PNG" and len(head) >= 24:
        width = int.from_bytes(head[16:20], "big")
        height = int.from_bytes(head[20:24], "big")
        return height > width

    # JPEG: walk the segment markers to the start-of-frame, which holds the size.
    i = 2
    while i + 9 < len(head):
        if head[i] != 0xFF:
            i += 1
            continue
        marker = head[i + 1]
        if marker in (0xC0, 0xC1, 0xC2, 0xC3):
            height = int.from_bytes(head[i + 5:i + 7], "big")
            width = int.from_bytes(head[i + 7:i + 9], "big")
            return height > width
        if marker in (0xD8, 0xD9) or 0xD0 <= marker <= 0xD7:
            i += 2
            continue
        i += 2 + int.from_bytes(head[i + 2:i + 4], "big")

    return False  # header unreadable: never reject on a guess


def image_is_usable(url):
    """Live, and the right shape for a 21:9 hero."""
    return image_is_live(url) and not image_is_portrait(url)


def image_is_live(url):
    """Catches a retired image, but not a repurposed one.

    A status check alone is not enough: some hosts answer 200 with a block page
    or placeholder rather than an image, so the content type is checked too.
    Neither check can tell whether the photo still shows a tattoo -- that is why
    every URL in this file was opened and looked at by hand.
    """
    for attempt in range(3):
        try:
            response = requests.head(url, timeout=15, allow_redirects=True)
            if response.status_code != 200:
                return False
            return response.headers.get("Content-Type", "").startswith("image/")
        except Exception:
            if attempt < 2:
                time.sleep(5)

    # Three failures in a row: treat the image as unusable. This used to return
    # True so a network blip could not block the weekly post, but that meant a
    # genuinely dead URL was published as a live one. Failing closed costs us a
    # fallback image; failing open costs us a wrong picture on a public page.
    print(f"Could not verify {url} after 3 attempts — treating as rotted")
    return False


# Every URL in TOPIC_POOL and below has been opened and looked at. That is the
# only check that works here.
#
# AUDITED 16 Dec 2026. The sentence above was true when each URL went in and
# false by the time anyone checked, because an ID that gets reassigned keeps
# returning HTTP 200 with a valid image. Three entries had rotted or died:
#   photo-1598300042247  -> a grey upholstered armchair
#   photo-1596462502278  -> a flatlay of makeup brushes and lipstick
#   flickr 52561627575   -> 403, gone
# All three were live. None of them was a tattoo. image_is_usable() cannot see
# this and never will, so re-view this list roughly every two months - download
# each URL and actually look at it. "It returns 200" is not the check. Keyword search was tried and abandoned: the
# public-domain pools return a canoe for "traditional tattoo", a digital skull
# for "tattoo artist" and a basket of sweet potatoes for "getting a tattoo".
# Each fallback carries its OWN alt text. Substituting a picture while keeping
# the old description is a guaranteed mismatch, and alt text is what a screen
# reader and a search engine actually read.
#
# A fifth fallback (flickr 52302686837) was removed: its Flickr page is
# login-gated, so the licence cannot be verified, and the frame is dominated by
# a wine bottle and glass — poor company for articles about healing skin.
FALLBACK_IMAGES = [
    ("https://images.unsplash.com/photo-1565058379802-bbe93b2f703a?auto=format&fit=crop&w=1400&q=80",
     "tattoo artist outlining a forearm piece in a studio"),
    ("https://images.unsplash.com/photo-1552627019-947c3789ffb5?auto=format&fit=crop&w=1400&q=80",
     "black and grey tattoo work on an arm"),
    ("https://live.staticflickr.com/7548/16058781110_029032b185_b.jpg",
     "tattoo artist reworking an existing forearm piece"),
]


def resolve_hero(topic):
    """Keep the topic's verified image, or swap in a fallback if it has rotted."""
    title, slug, tag, read_time, category, hero_image, hero_alt = topic
    if image_is_usable(hero_image):
        return topic
    reason = "has rotted" if not image_is_live(hero_image) else "is portrait: crops badly at 21:9"
    pool = random.sample(FALLBACK_IMAGES, len(FALLBACK_IMAGES))
    url, alt = next(((u, a) for u, a in pool if image_is_usable(u)), pool[0])
    print(f"Hero for '{slug}' {reason} — substituting a fallback")
    # The alt text travels with the image, never with the old topic.
    return (title, slug, tag, read_time, category, url, alt)


def pick_topic():
    used_file = ".github/scripts/used_topics.json"
    try:
        with open(used_file) as f:
            used = json.load(f)
    except FileNotFoundError:
        used = []

    # used_topics.json only remembers what this script generated. Four pool slugs
    # were also written by hand and published, so without the exists() check a
    # regenerated article would silently overwrite the live, edited version.
    available = [t for t in TOPIC_POOL
                 if t[1] not in used and not os.path.exists(f"{t[1]}.html")]
    if not available:
        used = []
        available = [t for t in TOPIC_POOL if not os.path.exists(f"{t[1]}.html")]
    if not available:
        raise SystemExit("Every pool topic is already published — add new topics.")

    topic = random.choice(available)

    used.append(topic[1])
    used = used[-8:]

    os.makedirs(os.path.dirname(used_file), exist_ok=True)
    with open(used_file, "w") as f:
        json.dump(used, f)

    return topic


INTERNAL_LINKS = [
    ("aftercare-guide.html", "tattoo aftercare guide"),
    ("fine-line-guide.html", "fine line tattoo guide"),
    ("find-tattoo-artist.html", "how to find a tattoo artist"),
    ("tattoo-trends-2025.html", "2025 tattoo trends"),
]


def generate_article(topic):
    title, slug, tag, read_time, category, hero_image, hero_alt = topic
    product = random.choice(AMAZON_PRODUCTS)
    links = random.sample(INTERNAL_LINKS, 2)
    link_text = "\n".join(f'  <a href="/InkSpire/{url}">{anchor}</a>' for url, anchor in links)

    prompt = f"""You are a professional tattoo content writer for Inkspire, a US tattoo website for an audience aged 18-35.
Write a complete, SEO-optimised article about: "{title}"

Requirements:
- 900-1200 words of genuinely useful content
- Open by addressing the subject directly. Do NOT paste the article title into the first
  sentence: titles with a colon cannot be worked into prose grammatically, and exact-match
  keyword stuffing reads as spam to readers and search engines alike. Write the opening the
  way a person would say it out loud.
- Never place a link in the first paragraph.
- NEVER invent, guess, or make up any URL or domain name. The ONLY links allowed in the
  entire article are the Amazon product link below and these two internal links, each used
  once, placed naturally where the topic fits:
{link_text}
- 4-6 H2 headings using <h2> tags
- One tip box using EXACTLY this HTML:
<div class="tip-box"><strong>Pro Tip</strong><p>your tip here</p></div>
- One product callout using EXACTLY this HTML (do not change class names):
<div class="product-callout">
  <img src="{product['img']}" alt="{product['name']}">
  <div class="product-callout-body">
    <div class="product-callout-name">{product['name'].upper()}</div>
    <div class="product-callout-desc">{product['desc']}</div>
    <a href="https://www.amazon.com/s?k={product['query']}&tag={AFFILIATE_TAG}" target="_blank" rel="noopener nofollow" class="btn-buy">Shop on Amazon →</a>
  </div>
</div>
- Writing style: confident, knowledgeable, conversational — like a trusted tattoo artist giving advice
- Output ONLY the HTML body content — no doctype, html, head, body tags, no front matter, no markdown code fences
- Use only <p>, <h2>, <h3>, <ul>, <li> tags plus the two special components above
- Do not add inline styles"""

    return generate_with_retry(prompt)


def save_article(topic, body, description):
    title, slug, tag, read_time, category, hero_image, hero_alt = topic
    today = datetime.date.today().isoformat()

    front_matter = f"""---
layout: article
title: "{title}"
description: "{description.replace('"', "'")}"
article_tag: "{tag}"
read_time: "{read_time}"
category: "{category}"
hero_image: "{hero_image}"
hero_alt: "{hero_alt}"
date: {today}
updated: "{today}"
---

"""

    with open(f"{slug}.html", "w", encoding="utf-8") as f:
        f.write(front_matter + body)

    print(f"Created: {slug}.html")


def write_card_copy(title, body):
    """An article's opening paragraph is a narrative warm-up, not a summary, so
    slicing it produced cards that trailed off mid-sentence. Ask for purpose-
    written copy instead and fall back to a clean slice only if parsing fails."""
    plain = re.sub(r"<[^>]+>", " ", body)
    plain = re.sub(r"\s+", " ", plain).strip()[:2500]

    prompt = f"""Here is a tattoo article titled "{title}":

{plain}

Write two things about it, for a site called Inkspire.

EXCERPT: one complete sentence, 90-120 characters, saying what the reader
will get out of the article. Concrete and specific — name the actual things
covered. No ellipsis, no trailing off, never repeat the title back.
Match this style: "Day-by-day healing instructions, best products, what to
avoid, and how to keep your ink vibrant for life."

DESCRIPTION: one sentence, 140-160 characters, for the Google search result.
Natural English a person would read aloud. Do not stuff the title into it.

Reply in EXACTLY this format and nothing else:
EXCERPT: [text]
DESCRIPTION: [text]"""

    try:
        reply = generate_with_retry(prompt)
        excerpt = re.search(r"^EXCERPT:\s*(.+)$", reply, re.MULTILINE)
        description = re.search(r"^DESCRIPTION:\s*(.+)$", reply, re.MULTILINE)
        if excerpt and description:
            return excerpt.group(1).strip().strip('"'), description.group(1).strip().strip('"')
        print("Card copy came back malformed — falling back")
    except Exception as e:
        print(f"Card copy generation failed ({e}) — falling back")

    first = re.search(r"<p>(.*?)</p>", body, re.DOTALL)
    text = re.sub(r"<[^>]+>", "", first.group(1)).strip() if first else ""
    text = re.sub(r"\s+", " ", text)
    if len(text) > 140:
        text = text[:140].rsplit(" ", 1)[0].rstrip(",;:") + "."
    return (text or f"A complete guide to {title.lower()}."), text[:155]


def add_to_homepage(topic, excerpt, keep=6):
    """Without a homepage link a new article is an orphan page: readers cannot
    reach it and search engines heavily discount it.

    This function trims the homepage to the `keep` newest cards, which used to
    orphan the guides it evicted — two pages had no inbound link from anywhere
    on the site. articles.html lists every page with `layout: article`
    automatically and is now linked from the homepage and from every article
    footer, so an evicted card is demoted rather than stranded. Keep that link
    in place if you change this.
    """
    title, slug, tag, read_time, category, hero_image, hero_alt = topic

    with open("index.html", encoding="utf-8") as f:
        html = f.read()

    if f'href="{slug}.html"' in html:
        print(f"{slug}.html already linked from homepage")
        return

    thumb = hero_image.replace("w=1400", "w=600&h=340").replace("_b.jpg", "_z.jpg")
    meta_bits = f'<span>{read_time}</span>'
    if category.strip().lower() != tag.strip().lower():
        meta_bits += f'<span>·</span><span>{category}</span>'

    card = (
        '      <article class="blog-card">\n'
        f'        <div class="blog-thumb"><img src="{thumb}" alt="{hero_alt}" loading="lazy"></div>\n'
        '        <div class="blog-body">\n'
        f'          <div class="blog-tag">{tag}</div>\n'
        f'          <h3 class="blog-title">{title.upper()}</h3>\n'
        f'          <p class="blog-excerpt">{excerpt}</p>\n'
        f'          <div class="blog-footer"><div class="blog-meta">{meta_bits}</div>'
        f'<a href="{slug}.html" class="blog-read">Read →</a></div>\n'
        '        </div>\n'
        '      </article>\n'
    )

    # The redesigned homepage builds its card grid with Liquid, looping over
    # site.pages where layout == article, newest first. A new article appears
    # there on the next build with no edit from this script, so there is
    # nothing to insert and nothing to trim. The hardcoded path below is kept
    # for the older markup in case the grid is ever reverted.
    if '<div class="ink-guide-grid">' in html:
        print("Homepage builds its grid from Liquid, nothing to insert")
        return

    anchor = '<div class="blog-grid">\n'
    if anchor not in html:
        print("Could not find a homepage grid to update, skipping")
        return
    html = html.replace(anchor, anchor + card, 1)

    grid = re.search(r'(<div class="blog-grid">\n)(.*?)(^    </div>)',
                     html, re.DOTALL | re.MULTILINE)
    if grid:
        cards = re.findall(r'      <article class="blog-card">.*?      </article>\n',
                           grid.group(2), re.DOTALL)
        if len(cards) > keep:
            html = html[:grid.start(2)] + "".join(cards[:keep]) + html[grid.end(2):]
            print(f"Homepage trimmed to the {keep} newest guides")

    with open("index.html", "w", encoding="utf-8") as f:
        f.write(html)
    print(f"Added {slug}.html to homepage")


if __name__ == "__main__":
    print("Generating weekly blog post...")
    topic = resolve_hero(pick_topic())
    print(f"Topic: {topic[0]}")
    body = generate_article(topic)
    excerpt, description = write_card_copy(topic[0], body)
    print(f"Excerpt: {excerpt}")
    save_article(topic, body, description)
    add_to_homepage(topic, excerpt)
    print("Done.")
