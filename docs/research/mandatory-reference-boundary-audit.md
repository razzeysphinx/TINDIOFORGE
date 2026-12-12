# F01 second pinned reference audit — security, boundaries and integration decisions

Fifteen complete files inspected as text at the exact commits below. This is additional targeted source/configuration evidence, not a comprehensive vulnerability audit, test execution, dependency resolution, or authorization to import. No upstream code or assets installed, copied or executed.

## UI UX Pro Max Skill
Repository: nextlevelbuilder/ui-ux-pro-max-skill, commit 95b29e8302d486bb41278b3e0d3602637d7e059a.
- [SECURITY.md](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill/blob/95b29e8302d486bb41278b3e0d3602637d7e059a/SECURITY.md), blob f7ca4b04a7f3ca44dbbf5264e54925d008aab3b6. Latest release/main only receive fixes; installer/search execution, traversal and unsafe writes are explicitly in scope.
- [.github/workflows/tests.yml](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill/blob/95b29e8302d486bb41278b3e0d3602637d7e059a/.github/workflows/tests.yml), blob f9280fd8ccd2151d8b173a6d8b3534927061cc4b. Offline data gate, Python regressions, Chromium preview E2E, gallery builds and isolated tarball smoke on Linux/Windows. Floating action tags, Python 3.x and npm build/install steps need independent reproducibility review.
- Decision: retain independent deterministic planner; a future read-only data adapter needs file-level dataset provenance and tests for paths, malformed data, reproducibility, ranking and false recommendations. Do not run its installer.

## Awesome DESIGN.md
Repository: voltagent/awesome-design-md, commit 7bbe41f49bf73c902d5825b4374976c3be3f3f62.
- [LICENSE](https://github.com/voltagent/awesome-design-md/blob/7bbe41f49bf73c902d5825b4374976c3be3f3f62/LICENSE), blob 5cea5d78a41df83eafe1fb9fc0710675a5b7acf6. MIT notice retention required.
- [CONTRIBUTING.md](https://github.com/voltagent/awesome-design-md/blob/7bbe41f49bf73c902d5825b4374976c3be3f3f62/CONTRIBUTING.md), blob ea8cab17e05320154e6b355b833dfffb9f77851b. Documents extracted visual languages and accompanying previews, not a generic design token corpus with independently verified third-party brand rights.
- Decision: reference documentation structure; generate original brand-specific DESIGN.md from authored tokens. Require checks against accidental copying of protected visual identities and assets.

## Impeccable
Repository: pbakaus/impeccable, commit bc91dceb9443dfa14e8c2f4b1e50cfeb30a8d382.
- [crates/browser/Cargo.toml](https://github.com/pbakaus/impeccable/blob/bc91dceb9443dfa14e8c2f4b1e50cfeb30a8d382/crates/browser/Cargo.toml), blob 25a0a1f75b376644511d66460ad405ad0cd205cc. Browser crate uses WebSocket handshake, image codecs, URL encoding, hash and Unix libc dependencies.
- [crates/mcp/Cargo.toml](https://github.com/pbakaus/impeccable/blob/bc91dceb9443dfa14e8c2f4b1e50cfeb30a8d382/crates/mcp/Cargo.toml), blob 7c4e0a2093c7fbe3c55de720e4d4d5205f3d44eb. Local stdio server proxies account-service tools under CLI sign-in; image processing and account dependency mean this is not an offline quality-only adapter.
- [NOTICE.md](https://github.com/pbakaus/impeccable/blob/bc91dceb9443dfa14e8c2f4b1e50cfeb30a8d382/NOTICE.md), blob b3b0b36f8cacff90fe8fab2c9a17c69b0365cea6. Third-party MIT platform references, OFL fonts and MPL-2.0 consent rules impose separate obligations.
- Decision: independently implement quality checks; if later integrating a local binary, isolate process/network, verify hashes, resolved dependencies and notices; test browser access, image bounds, authentication/credential isolation and output validation. No account/MCP service enabled.

## Taste Skill
Repository: leonxlnx/taste-skill, commit 952435f63acece7d2fcb4b4d3c1786c1c43603e0.
- [LICENSE](https://github.com/leonxlnx/taste-skill/blob/952435f63acece7d2fcb4b4d3c1786c1c43603e0/LICENSE), blob 48a2f6640b81ff8eca9ce7f6a96337692713ef5b. MIT with notice retention; asset rights still require separate review.
- [.github/workflows/check-skills.yml](https://github.com/leonxlnx/taste-skill/blob/952435f63acece7d2fcb4b4d3c1786c1c43603e0/.github/workflows/check-skills.yml), blob 27a972227da05eca572613e9069b7c20aabc1c4b. YAML frontmatter, UTF-8 and JS syntax tests; no browser interaction, accessibility or shader performance guarantee in this workflow.
- Decision: reference art direction and interaction concepts, not execution of installer/hooks; any candidate motion requires actual reduced-motion, keyboard, resource cleanup, WebGL fallback and device tests.

## MotionSites AI
Repository: Motionsites-AI/claude-skill, commit a57e6d245ec4982fd804db5ac38711569bdfd094.
- [LICENSE](https://github.com/Motionsites-AI/claude-skill/blob/a57e6d245ec4982fd804db5ac38711569bdfd094/LICENSE), blob a3d8ddfaa8798fbd4d12b91b10701e4da1124ac4. MIT instructions/scripts but separate restrictions against prompt/media collection redistribution.
- [shoot.py](https://github.com/Motionsites-AI/claude-skill/blob/a57e6d245ec4982fd804db5ac38711569bdfd094/plugins/motionsites-web-builder/skills/motionsites-web-builder/scripts/shoot.py), blob acd6f84f516d573c51858c11ef78047591d92410. Browser screenshots at desktop/mobile and early paint; collects console, requests, overflow and media/font state; Chrome fallback reports screenshots only. Input permits arbitrary URLs/local files and output directory; no network allowlist in inspected file. Not safe to expose unmodified as a remote browser service.
- Decision: implement independent local-only browser QA with fixed time/resource limits, no third-party media collections, explicit distinction between captured evidence and unrun checks.

## Hypit
Repository: hypit-ai/hypit, commit 11ddf34c5a5f20cc17e82e9277fc879d2c371fd3.
- [LICENSE](https://github.com/hypit-ai/hypit/blob/11ddf34c5a5f20cc17e82e9277fc879d2c371fd3/LICENSE), blob 65d9981230b9c6668784f80a3d2830ab0a148788. Modified Apache terms restrict third-party hosted/multi-tenant operation and commercial redistribution absent authorization, with branding conditions; output rights are separately described and third-party terms may apply.
- [packages/credential-store-local/package.json](https://github.com/hypit-ai/hypit/blob/11ddf34c5a5f20cc17e82e9277fc879d2c371fd3/packages/credential-store-local/package.json), blob b6e89e760b421749aff9e613789719fa1262e150. Private workspace package with activation entry, local runtime and atomic-file development dependency.
- [packages/credential-store-env/package.json](https://github.com/hypit-ai/hypit/blob/11ddf34c5a5f20cc17e82e9277fc879d2c371fd3/packages/credential-store-env/package.json), blob 042df528e107249971b00ac3c3592b909e0d9590. Separate private env credential activation package, runtime peers. Manifests do not demonstrate secret storage safety.
- [.github/workflows/ci.yml](https://github.com/hypit-ai/hypit/blob/11ddf34c5a5f20cc17e82e9277fc879d2c371fd3/.github/workflows/ci.yml), blob 1a6e315cbfb0b8d2ffc59ea3c7c52c59b3f16f14. Read-only workflow permission, pinned checkout/pnpm/Node actions, frozen pnpm lock and 20-minute Linux/Windows checks; installs system ffmpeg and runs type/test checks. FFmpeg versions and actual render reproducibility remain unverified.
- Decision: no Hypit embedding, provider activation, commercial redistribution or tenant hosting. A future independent media adapter requires legal review, explicit authorization, isolated credentials, local media rights, quotas and testable offline render contracts.

## Remaining audit boundary
The above file-level evidence complements prior pinned tree and source inspection, but no upstream release binary or dependency closure was independently scanned/executed here. Full repository audits, dependency/CVE review, specific component licensing and browser performance remain open. No source import approvals changed.
