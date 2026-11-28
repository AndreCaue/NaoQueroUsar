from pathlib import Path
import re

p = Path('.planning/phases/32-hardening-regression-operations/32-VALIDATION.md')
text = p.read_text(encoding='utf-8')

old_start = "## Per-task Verification Map\n\n| task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |\n|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|"
old_end = "*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*"

start = text.index(old_start)
end = text.index(old_end, start) + len(old_end)

new_block = """## Per-task Verification Map

| task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 32-01-01 | 01 | 1 | HARD-01 | T-32-01 | IG draft/validation enforces backend rules (2200 cap, deterministic template/normalization, safe text/no contact leak, no invented confidential company) with safe pt-BR errors; `>30 hashtags`/link-na-bio remain Phase 30 D-09 UI-only (no fabricated backend enforcement) | unit/integration | `cd backend && pytest -q tests/test_social_post_generation.py tests/test_ig_media_validation.py tests/test_admin_instagram_social_posts.py -k "instagram or 2200 or caption or media or draft"` | ✅ (extend as gaps found) | ⬜ pending |
| 32-01-01 | 01 | 1 | HARD-01 | T-32-02 | IG/FB idempotency prevents duplicate publish on external_id/published/ambiguous reconciliation | unit/integration | `cd backend && pytest -q tests/test_social_idempotency.py tests/test_social_publish_pipeline.py -k "idempoten or ambiguous or reconcile"` | ✅ | ⬜ pending |
| 32-01-01 | 01 | 1 | HARD-01 | T-32-03 | Transient retry/backoff is bounded and safe; exhausted/final/manual retry semantics do not create blind retries | unit/integration | `cd backend && pytest -q tests/test_social_retry_policy.py tests/test_social_publish_pipeline.py tests/test_admin_social_retry_api.py -k "retry or backoff"` | ✅ | ⬜ pending |
| 32-01-01 | 01 | 1 | HARD-01 | T-32-04 | Ambiguous FB/IG outcomes do not trigger blind auto-retry; IG reconciliation required before publish retry | unit/integration | `cd backend && pytest -q tests/test_facebook_publisher.py tests/test_instagram_publisher.py tests/test_social_publish_pipeline.py -k "ambig"` | ✅ | ⬜ pending |
| 32-01-01 | 01 | 1 | HARD-01 | T-32-05 | IG 2207042/content_publishing_limit becomes blocked actionable state with no retry storm; FB rate/transient classification remains safe | unit/integration | `cd backend && pytest -q tests/test_facebook_publisher.py tests/test_instagram_publisher.py tests/test_social_publish_pipeline.py -k "rate or 2207042 or content_publishing_limit"` | ✅ | ⬜ pending |
| 32-01-01 | 01 | 1 | HARD-01 | T-32-06 | Error mapping remains transient/permanent/ambiguous/unknown with pt-BR safe messages and no secrets/tokens in logs/responses | unit | `cd backend && pytest -q tests/test_facebook_publisher.py tests/test_instagram_publisher.py tests/test_social_publish_pipeline.py -k "transient or permanent or ambiguous or unknown or safe"` | ✅ (extend for matrix) | ⬜ pending |
| 32-01-02 | 01 | 1 | HARD-01 | T-32-07 | Facebook Regression Gate covers full FB cycle (draft/generation, approval/site-first, async publish, status/logs seguros, retry/idempotency, reconnect/safe error) with no IG-induced regression; gate runs in normal pytest and is evidenced in 32-VERIFICATION | integration/contract | `cd backend && pytest -q tests/test_facebook_publisher.py tests/test_instagram_publisher.py tests/test_social_publish_pipeline.py tests/test_social_post_generation.py tests/test_ig_media_validation.py tests/test_social_retry_policy.py tests/test_social_idempotency.py tests/test_admin_social_publish.py tests/test_admin_social_retry_api.py tests/test_admin_social_status_api.py tests/test_admin_instagram_social_posts.py tests/test_social_worker_claim.py tests/test_social_publisher.py` | ✅ (extend/select explicit gate) | ⬜ pending |
| 32-02-01 | 02 | 2 | HARD-02 | N/A | Operational doc covers env vars, manual Meta checklist handoff, token expiry/reconnect/rotation, and IG publish troubleshooting states; .env.example aligned canonically | doc/manual verification | `cd backend && pytest -q tests/test_docs_meta_instagram.py` | ✅ (doc exists; expand) | ⬜ pending |
| 32-02-02 | 02 | 2 | HARD-01,HARD-02 | N/A | 32-VERIFICATION.md records HARD-01 scenario matrix, explicit Facebook Regression Gate block, and manual Meta handoff marked not executed when applicable | doc/manual verification | `python -c "from pathlib import Path; t=Path('.planning/phases/32-hardening-regression-operations/32-VERIFICATION.md').read_text(encoding='utf-8'); assert 'HARD-01 Scenario Matrix' in t; assert 'Facebook Regression Gate' in t; assert 'Manual Meta Handoff' in t"` | ❌ W0 (created by 32-02-02) | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*"""

p.write_text(text[:start] + new_block + text[end:], encoding='utf-8')
print('ok')
