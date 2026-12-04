# Local release preparation

Status: GitHub repository and static Production site published. The owner approved the first Vercel Production upload after the CLI rejected a preview-first deployment. All three 60-case workflow recordings are complete and the final export is prepared; the final static redeployment and hosted verification remain pending.

GitHub destination: [Vinayk393/ledgerlens](https://github.com/Vinayk393/ledgerlens), created through the verified GitHub Desktop account. The pushed HEAD was verified with `git ls-remote`. The owner requested public publication and profile pinning. No personal access token or password was used.

Vercel destination: [ledgerlens-umber.vercel.app](https://ledgerlens-umber.vercel.app), project `alpha-bfea/ledgerlens` under the existing **Alpha Hobby** scope. The CLI required the first deployment to target Production; the owner explicitly approved it. The first build exposed an overbroad `.vercelignore` rule, which was corrected before the successful build. Four key hosted JSON files were checked byte-for-byte against local exports. Project settings pin Node 24, frontend install/build commands and `frontend/out` static output; Vercel Authentication was disabled so visitors can reach the site. Vercel Git is connected to `Vinayk393/ledgerlens` on `main`. The final evaluation export still needs a redeployment.

## Exact publication boundaries

The source repository includes Python/TypeScript source, locked dependencies, migrations, software tests, CI workflow, documentation, selected screenshots/walkthrough, and deliberately prepared static JSON artifacts. It excludes `data/`, `work/`, virtual environments, model weights, node_modules, caches, environment files, database volumes and rejected private model response fields.

The Vercel build uses repository root, framework preset Other (`framework: null`), `npm ci --prefix frontend`, `npm run build --prefix frontend`, and static output `frontend/out`. It creates no API functions, model connections, remote database or paid service dependency. Runtime inference remains local. The .vercelignore prevents unrelated raw/local data and backend/runtime files from entering a manual Vercel upload.

The static export contains only intended aggregate cells, bounded public complaint source fields, recorded actual tool traces/provenance, and inspectable evaluation artifacts. It never downloads the complete raw database into a browser. Snapshot limitations, unavailable narratives, nonrandom examples and unreviewed semantic labels remain visible. Every public artifact must match the release manifest after final build.

## Final release package

Refresh the source inventory and checksum manifest, public export byte totals, test results, screenshots at 390/768/1440px, recorded walkthrough and outstanding review items after the final evaluation. Pin the repository on the requested GitHub profile, redeploy the final static build and verify the hosted site without local services.

Evaluation human evidence-support review is outstanding. Automatic checks, recorded model runs and software CI must not be presented as reviewed full-task accuracy. A complete local experiment is a prerequisite for summary automatic-check counts. Incomplete workflow summaries are withheld.

Official build references checked during implementation: [Next.js static exports](https://nextjs.org/docs/app/guides/static-exports) and [Vercel static configuration](https://vercel.com/docs/project-configuration/vercel-json#framework). A local static build is verified separately from an unperformed hosted preview.

The repository-root package manifest declares Node 24 for Vercel; its build delegates to the separately locked frontend. The proposed source license is MIT (LICENSE); upstream data/dependency/model provenance is retained in NOTICE. These files remain part of the owner's concrete release review.

Destination verification: the GitHub connector is authenticated to a different account. Do not use it to create or push this repository. Chrome settings were refreshed and verified as `Vinayk393`, matching the owner's existing Vercel-linked repositories. Use the requested Chrome/GitHub Desktop flow, not new passwords or personal-access tokens. No account settings were changed.

Vercel rejected a preview-only first deployment because the project had no prior deployments. The owner authorized the required first Production deployment to `alpha-bfea/ledgerlens`. The first public site displayed an honestly incomplete evaluation; the completed 8B export will replace it in the next deployment.

Deployment tooling: Vercel CLI 68.6.0 is installed only under ignored `work/release-tools`, with its own lockfile; no global installation is required. Official documentation confirms CLI deployments without `--prod` target preview: https://vercel.com/docs/deployments/environments . GitHub Desktop manages the verified `Vinayk393` checkout; the connected GitHub app and shell CLI have different identities and must not be used for repository publication under this account.
