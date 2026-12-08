# GovZa Knowledge Base & Verification Policy

## Scope

GovZa initially focuses deeply on two Zambian institutions:

1. **PACRA (Patents and Companies Registration Agency)** — `https://www.pacra.org.zm`
   - Private Company Limited by Shares Incorporation (`company-incorporation`)
   - Business Name Registration (`business-name-registration`)
   - Choosing Between a Business Name and a Limited Company (`business-name-vs-limited-company`)
2. **ZRA (Zambia Revenue Authority)** — `https://www.zra.org.zm`
   - TPIN Registration (`tpin-registration`)
   - Business Tax Registration & Taxpayer Account Guidance (`zra-tax-registration`)

## Source Verification & Anti-Hallucination Rules

- **Official Domains Prioritized**: `pacra.org.zm`, `zra.org.zm`, `.gov.zm`.
- **Every service and fee record stores**: `source_url`, `verification_status` (`verified`, `unverified`, `pending_review`, `outdated`), `last_verified_at`, and `next_review_date`.
- **Unverified Fees**: When a fee is not verified (such as the Business Name statutory tariff in our baseline seed), GovZa never guesses a number—it responds: `"Fee not currently verified. Please confirm with the relevant institution."`
- **RAG Retrieval**: Only `is_published = true` and non-`outdated` knowledge chunks are queried. Every retrieved chunk used in a call is recorded on `conversations.retrieved_sources_json` and `call_messages.citations_json`.

## Adding & Updating Knowledge Without Code Changes

1. Sign in to the Admin Dashboard → **Government Services** or **Knowledge Base**.
2. Create or edit records, attach official source URLs, or import a PDF/text document (`/api/v1/admin/knowledge/import-file`).
3. Review and click **Verify** and **Publish** to make the updated facts live for voice callers.
