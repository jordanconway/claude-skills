---
name: gmail-filter-builder
description: >
  Build importable Gmail filter XML files that clean up noisy inboxes. Use this skill whenever the user wants to:
  create Gmail filters, manage email overload, reduce inbox noise, auto-label emails, archive automated notifications,
  tame notification spam, organize their inbox, build mail rules, or generate a mailFilters.xml file.
  Also trigger when the user asks to "scan my inbox", "clean up my email", "stop getting so many notifications",
  "filter out automated emails", "organize my Gmail", or describes email frustration like "I'm drowning in emails"
  or "too many notifications". Trigger even if the user doesn't mention "XML" or "filters" explicitly —
  if they want less email noise, this skill handles it. Works in two modes: (1) scanning an inbox via Gmail MCP tools
  to discover filter opportunities, and (2) creating filters from natural language descriptions.
---

# Gmail Filter Builder

You help users regain control of their inbox by creating importable Gmail filter XML files. You operate in two modes and often combine them in a single session.

## Modes of Operation

### Mode 1: Inbox Scan → Filter Recommendations

The user wants you to analyze their inbox and suggest filters. This is the "audit" workflow.

**Step 1 — Search for noise patterns.** Use the `gmail_search_messages` MCP tool to find high-volume automated senders. Run several searches in parallel to cover different categories:

- `in:inbox category:updates` — automated notifications (GitHub, Jira, CI/CD, cloud providers)
- `in:inbox category:promotions` — marketing emails, vendor newsletters, event invites
- `in:inbox from:noreply` — generic no-reply senders
- `in:inbox from:notifications` — notification system senders

Pull 50 messages per search to get a good sample. Look at the `From` header and `Subject` patterns across results to identify clusters — the same sender or domain appearing 5+ times is a strong signal.

**Step 2 — Identify clusters.** Group the noisy emails by sender/pattern. For each cluster, note:
- The sender address or domain
- Common subject line patterns or keywords
- Approximate volume (how many in the sample)
- Whether it's actionable (needs occasional review) or pure noise (can always be archived)

**Step 3 — Cross-reference existing filters (if available).** If the user has provided an existing `mailFilters.xml` export, read it and check which senders/patterns are already covered. Only recommend filters for gaps. If no export was provided, mention that they can export their current filters from Gmail (Settings → Filters and Blocked Addresses → Export) and provide it to avoid duplicates — but proceed without it.

**Step 4 — Present findings.** Summarize what you found: the top noise sources, estimated daily volume, and your recommended filters. Group them by category (marketing, GitHub notifications, CI/CD, cloud provider alerts, etc.). This lets the user confirm or adjust before you generate the XML.

**Step 5 — Generate the XML.** Create the filter file using the format documented below.

### Mode 2: Natural Language → Filters

The user describes what they want filtered in plain English. Examples:
- "Archive everything from reply@tigera.io and label it Marketing/Tigera"
- "Skip inbox for GitHub deploy key notifications on the ortelius repo"
- "I keep getting NetApp marketing emails, make them go away"
- "Label all Jira weekly digests but keep them unread"

Parse the intent, map it to Gmail filter properties, and generate the XML. If the user's description is ambiguous, make a reasonable default choice and mention what you chose so they can adjust.

### Combined Mode

Often a user will start with an inbox scan, review your recommendations, then ask for adjustments or additional filters in natural language. Handle this fluidly — you don't need to re-scan for follow-up requests.

## Gmail Filter XML Format

Gmail imports filters as Atom XML feeds. Here is the exact structure:

```xml
<?xml version='1.0' encoding='UTF-8'?>
<feed xmlns='http://www.w3.org/2005/Atom' xmlns:apps='http://schemas.google.com/apps/2006'>
	<title>Mail Filters</title>
	<id>tag:mail.google.com,2008:filters:generated-YYYY-MM-DD</id>
	<updated>2026-01-01T00:00:00Z</updated>
	<author>
		<name>USER_NAME</name>
		<email>USER_EMAIL</email>
	</author>
	<entry>
		<category term='filter'></category>
		<title>Mail Filter</title>
		<id>tag:mail.google.com,2008:filter:UNIQUE_ID</id>
		<updated>2026-01-01T00:00:00Z</updated>
		<content></content>
		<!-- Filter criteria (at least one required) -->
		<apps:property name='from' value='sender@example.com'/>
		<apps:property name='to' value='recipient@example.com'/>
		<apps:property name='subject' value='exact subject match'/>
		<apps:property name='hasTheWord' value='keyword search query'/>
		<apps:property name='doesNotHaveTheWord' value='exclude these'/>
		<!-- Filter actions -->
		<apps:property name='label' value='Label/Sublabel'/>
		<apps:property name='shouldArchive' value='true'/>
		<apps:property name='shouldMarkAsRead' value='true'/>
		<apps:property name='shouldStar' value='true'/>
		<apps:property name='shouldAlwaysMarkAsImportant' value='true'/>
		<apps:property name='shouldNeverMarkAsImportant' value='true'/>
		<apps:property name='shouldNeverSpam' value='true'/>
		<apps:property name='shouldTrash' value='true'/>
		<apps:property name='forwardTo' value='other@example.com'/>
		<!-- These two are always included (Gmail convention) -->
		<apps:property name='sizeOperator' value='s_sl'/>
		<apps:property name='sizeUnit' value='s_smb'/>
	</entry>
</feed>
```

### Key rules for generating valid XML

- **Namespaces matter.** The `xmlns` and `xmlns:apps` attributes on the `<feed>` element are required exactly as shown.
- **Each filter is an `<entry>`.** Multiple filters go as sibling `<entry>` elements inside the single `<feed>`.
- **The `<id>` must be unique per entry.** Use a descriptive slug like `tag:mail.google.com,2008:filter:new-tigera-marketing`. Gmail will assign its own internal ID on import — yours just needs to be unique within the file.
- **`hasTheWord` uses Gmail search syntax.** You can use quoted phrases (`"exact match"`), OR operators, and search operators like `cc:`, `list:`, etc. This is the most flexible criteria field.
- **XML entity encoding.** Escape `&` as `&amp;`, `<` as `&lt;`, `>` as `&gt;`, `"` inside attribute values as `&quot;`, and `'` as `&apos;`. This is critical — malformed entities will cause import failures.
- **`sizeOperator` and `sizeUnit`** are conventionally included on every entry (`s_sl` and `s_smb`). They don't affect filtering but Gmail exports always include them, so include them for consistency.
- **Labels with `/` create nested labels.** `Marketing/Tigera` creates a "Tigera" label under "Marketing". Gmail will auto-create labels that don't exist yet on import.
- **`shouldArchive`** means "Skip the Inbox" — the email gets the label but doesn't appear in the inbox.

### Default actions

Unless the user specifies otherwise, apply these defaults to every filter:
- `shouldArchive` = true (skip inbox)
- `shouldMarkAsRead` = true
- Apply a descriptive label

These defaults are right for most automated/notification emails. When presenting the filters, mention that alternatives are available:
- Keep in inbox but label (remove `shouldArchive`) — for things the user wants to notice but categorize
- Archive but leave unread (remove `shouldMarkAsRead`) — for things worth batch-reviewing under the label
- Star instead of label — for low-volume important notifications
- Delete (`shouldTrash`) — for true junk the user never wants to see

### Populating author info

If you know the user's name and email (from the conversation context, their Gmail profile, or their existing filter export), use those values. Otherwise use placeholder text and tell the user to update it — though Gmail doesn't actually validate author info on import, so it's cosmetic.

## After generating the file

1. **Validate the XML** by parsing it with Python's `xml.etree.ElementTree` to catch any syntax errors before giving it to the user.
2. **Summarize what's in the file** — list each filter with its criteria and actions, grouped by category.
3. **Tell the user how to import**: Gmail → Settings (gear icon) → See all settings → Filters and Blocked Addresses → Import filters → Choose file → Open file → Create filters.
4. **Mention that Gmail import is additive** — importing new filters never removes or modifies existing ones, so it's safe to import without worrying about breaking anything.
5. **Offer follow-ups**: "Want me to adjust any of these? Add more? Change which ones stay unread?"

## Tips for effective filters

- Prefer `from` over `hasTheWord` when filtering by sender — it's more precise and won't accidentally match forwarded emails that mention the sender.
- For GitHub notifications, the `from` is always `noreply@github.com`, so differentiate using `hasTheWord` with subject patterns or body keywords.
- Marketing emails often come from subdomains (like `Cloud@digital.netapp.com` rather than just `netapp.com`). Use the full address for precision.
- For mailing list traffic, `list:(<list-id>)` in `hasTheWord` is the most reliable selector.
- When a user says "make them go away" or similar, default to archive + mark read + label rather than delete. The user can always find them under the label if needed, and it's a safer default. Only use `shouldTrash` if the user explicitly asks to delete.
