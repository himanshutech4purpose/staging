# 1. High-level architecture

Think of each **RPA bot** as having a “spec” + “scraper implementation” behind it.

Your new **Agentic Workflow** :

**1. Monitor & detect structural changes**
    a. Either:
       i. Use a tool like changedetection.io (or similar) to watch key pages,
          or
ii. Build a custom lightweight “DOM snapshot + diff” service.
    b. Trigger when there’s a _meaningful_ change (not just ads/random).
**2. Fetch context for the agent**
    a. Latest HTML/DOM of the target page.
    b. Previous HTML/DOM snapshot that the scraper was built for.
    c. Current scraping code (selector config / RPA script / Playwright code /
       etc.).
    d. A formal “data contract”: what fields we _must_ extract (product_name,
       price, etc.).
**3. LLM Refactor Agent**
    a. Receives: old_dom, new_dom, current_scraper_code, data_contract.
    b. Task: produce **updated scraping code/config** , plus an explanation of
       what changed.
**4. Validation Agent**
    a. Runs the updated code against:
       i. The changed page (new DOM).
ii. Optionally a few similar URLs.
    b. Compares actual extracted data vs data_contract expectations.
    c. If failures → either retry with more hints or escalate to human.
**5. Deployment / RPA update**
    a. If tests pass:
       i. Commit updated code to your repo (with CI).
ii. Or push updated config to your RPA orchestrator.
    b. Optionally notify a human with a diff & summary.


# 2. What your “change detection” step should actually

# output

For your use case, we don’t just want “this page changed”; we want **LLM-friendly
deltas**.

## Minimum data to capture per monitored page

- url
- timestamp_before, timestamp_after
- html_before (raw or cleaned, maybe boilerplate-stripped)
- html_after
- Optional: **DOM diff summary** , such as:
    o Nodes removed/added around the selectors you care about.
    o Changes in table headers / list structures.
    o CSS class changes around the target elements.

You can do this in two ways:

**_A. Wrap changedetection.io_**

If you self-host changedetection.io, you can:

- Configure it to:
    o Watch HTML or specific CSS selectors.
    o Trigger **webhooks** when changes are detected.
- Your webhook handler (in your agent framework) then:
    o Fetches the old/new snapshots via changedetection.io API or stores them
       externally.
    o Normalizes them (preprocess HTML, strip noise).
    o Kicks off the LLM workflow.

Pros: battle-tested monitoring; you don’t reinvent scheduling, login flows, etc.
Cons: you need to bridge from “text diff” to “structural diff”.

**_B. Custom DOM-diff service_**

You can roll your own with a headless browser (Playwright, Puppeteer) and:

- On each run:
    o Load the page


```
o Remove noisy regions (ads, tracking scripts, randomized IDs).
o Serialize DOM:
▪ e.g. outerHTML of a known container (table, main content div), or
▪ reduced representation: tag tree, attributes, and text tokens.
```
- Store last snapshot, and compute diffs:
    o Key structural changes:
       ▪ <table> → <div> grid
       ▪ <td> → <span> layout
       ▪ class name changes on elements you target
       ▪ XPath/CSS path changes around previous selectors

This can produce a **compact JSON diff** the LLM can reason about instead of dumping
full HTML.

# 3. How the LLM should update scraping code

You’ll want a dedicated **“Scraper Refactor Agent”** with a strong contract.

## Inputs to the agent

- **Scraping target spec** (must-have):

{
"entity": "Product",
"fields": [
{"name": "name", "required": true},
{"name": "price", "required": true},
{"name": "availability", "required": false}
]
}

- **Old selector/config** (or code):
    o For RPA this might be XPaths/CSS selectors in a JSON config.
    o Or full script (Playwright/Selenium/RPA tool DSL).
- **Old DOM excerpt** :
    o Only the relevant part of the HTML the scraper used to operate on.
- **New DOM excerpt** :
    o The same region from the new page (you can re-locate via text anchors).


- **Diff summary** :
    o e.g. “Product name moved from span.product-name to h2.product-title”.
- **Constraints** :
    o Language / framework (e.g., “Only modify the ‘locators’ section, no logic
       changes”).
    o Idempotent style (avoid global refactors).

## Outputs from the agent

- new_scraper_code or new_scraper_config
- migration_notes:
    o What changed in the page
    o What selectors were updated
    o Any assumptions (e.g. “Assuming price is always first numeric pattern in
       this block”)
- Optional: **test vectors** :
    o Example url + expected extracted values (from visible text).

## Prompting patterns

You can use patterns like:

- **Constrained patching** :
    o “Return only a unified diff patch against the given file.”
- **Single-file API contract** :
    o “You must only modify fields inside the JSON selectors object.”

That makes it easier to safely merge changes and minimizes hallucinated rewrites.

# 4. Integration with your existing RPA bots

Depends how your bots are defined:

## Case 1: Bots are code-based (Python/Playwright/Selenium)

- Store each scraper in Git:
    o scraper_product_page.py, etc.
- Agent produces a **patch** (diff) that modifies:
    o Locators


```
o Minimal logic around them
```
- Flow:
    o Agent creates patch →
    o CI pipeline applies patch in a branch →
    o Test runner executes scraper against staging URLs →
    o If all tests green, auto-merge & deploy.

You can automate steps 1–4 with your agentic framework + GitHub/GitLab APIs.

## Case 2: Bots are RPA-platform based (UiPath, Automation Anywhere,

## Power Automate, etc.)

- If your bots use selector configs (e.g., JSON/XML inside the platform):
    o Maintain a **shadow representation** of selectors in your own JSON model.
    o Agent modifies your JSON.
    o A small “adapter” script syncs JSON changes into the actual RPA project
       (via platform APIs or export/import).
- If they are mostly UI heuristics (anchors, image-based):
    o This becomes trickier – but LLM can still update:
       ▪ Window titles,
       ▪ Text anchors,
       ▪ Element labels used as references.

Either way, try to refactor your bots so that **“what to scrape” = configuration**
(selectors, patterns) and the flow steps are stable.

# 5. Hardening: tests, safety, and human-in-loop

This is where the system becomes production-ready instead of just a toy.

## A. Snapshot-based regression tests

Maintain a small “test corpus”:

- URLs + expected fields:

{
"url": "https://example.com/product/123",
"expected": {
"name": "Sample Product",


"price": "₹1,299",
"availability": "In Stock"
}
}

Your validation agent should:

1. Run the updated scraper.
2. Compare results to expectations (with some tolerance for formatting).
3. Fail if required fields are missing/empty/unparseable.

## B. Semantic sanity checks (LLM-backed)

You can use a _second_ LLM to sanity-check the output:

- Does price look like a plausible currency?
- Is name actually a product name and not an entire paragraph?
- Are we scraping content from the right section (e.g., not “related products”
    instead of main product)?

This can be done with lightweight prompts and no code-mod.

## C. Human-in-loop for high-risk bots

For some critical RPAs:

- Route change events to a human review queue:
    o Show:
       ▪ before/after screenshots,
       ▪ old vs new scraped values,
       ▪ the code diff.
- Let humans approve/reject the updated scraper before deployment.

Your agentic framework can:

- Generate a nice markdown/HTML summary,
- Send it via Slack/email,
- Provide “Approve” / “Reject” hooks as web endpoints.

## D. Rollback strategy

If a deployment later shows anomalies (sudden scrap failure, odd values):


- Keep previous scraper versions tagged by timestamp.
- On repeated failure threshold, your orchestrator:
    o automatically rolls back scraper to last known good version,
    o flags the incident for investigation.

# How this maps to your agent framework mentally

You could define nodes something like:

1. MonitorNode
    a. Input: None (scheduled)
    b. Output: { url, dom_before, dom_after, diff_summary }
2. ScraperContextFetcherNode
    a. Uses url to fetch:
       i. scraper_config,
ii. data_contract,
iii. test_cases.
3. ScraperRefactorAgent (LLM tool)
    a. Input: change context + current config
    b. Output: updated code/config + migration notes.
4. ScraperTestRunnerNode
    a. Runs the scraper against test URLs.
    b. Produces pass/fail + metrics.
5. [Optional] ScraperSanityCheckAgent
    a. Semantic validation of scraped data.
6. DeploymentNode
    a. If all good:
       i. Commit to Git / update RPA platform.
    b. If not, branch to HumanReviewNode.
7. HumanReviewNode
    a. Summarizes everything and waits for approval token.


