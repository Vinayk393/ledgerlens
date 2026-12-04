# Local release preparation

Status: unpublished. No repository push, remote preview upload or production deployment has occurred. Owner approval is required before source/data becomes public or production is published.

Proposed GitHub destination: `Vinayk393/ledgerlens`, using the verified Chrome/GitHub Desktop identity. The repository has not been created or pushed. Visibility and creation require owner approval. No personal access token or password is needed; use the existing GitHub Desktop/browser sign-in.

Proposed Vercel destination: `alpha-bfea/ledgerlens`, under the existing signed-in **Alpha Hobby** scope verified in Chrome. The project name remains a proposal until creation. No account/project has been created or billed. Verify a preview before production; show the actual preview URL and final production destination before approval. No URL is claimed to be reserved or available.

## Exact publication boundaries

The source repository includes Python/TypeScript source, locked dependencies, migrations, software tests, CI workflow, documentation, selected screenshots/walkthrough, and deliberately prepared static JSON artifacts. It excludes `data/`, `work/`, virtual environments, model weights, node_modules, caches, environment files, database volumes and rejected private model response fields.

The Vercel build uses repository root, framework preset Other (`framework: null`), `npm ci --prefix frontend`, `npm run build --prefix frontend`, and static output `frontend/out`. It creates no API functions, model connections, remote database or paid service dependency. Runtime inference remains local. The .vercelignore prevents unrelated raw/local data and backend/runtime files from entering a manual Vercel upload.

The static export contains only intended aggregate cells, bounded public complaint source fields, recorded actual tool traces/provenance, and inspectable evaluation artifacts. It never downloads the complete raw database into a browser. Snapshot limitations, unavailable narratives, nonrandom examples and unreviewed semantic labels remain visible. Every public artifact must match the release manifest after final build.

## Final approval package

Prepare a source file inventory and checksum manifest, public export byte totals, test results, screenshots at 390/768/1440px, recorded walkthrough, and outstanding review items. The owner reviews these concrete contents and destinations before any upload. After preview authorization, verify the hosted static site with local services off; production still requires separate explicit approval.

Evaluation human evidence-support review is outstanding. Automatic checks, recorded model runs and software CI must not be presented as reviewed full-task accuracy. A complete local experiment is a prerequisite for summary automatic-check counts. Incomplete workflow summaries are withheld.

Official build references checked during implementation: [Next.js static exports](https://nextjs.org/docs/app/guides/static-exports) and [Vercel static configuration](https://vercel.com/docs/project-configuration/vercel-json#framework). A local static build is verified separately from an unperformed hosted preview.

The repository-root package manifest declares Node 24 for Vercel; its build delegates to the separately locked frontend. The proposed source license is MIT (LICENSE); upstream data/dependency/model provenance is retained in NOTICE. These files remain part of the owner's concrete release review.

Destination verification: the GitHub connector is authenticated to a different account. Do not use it to create or push this repository. Chrome settings were refreshed and verified as `Vinayk393`, matching the owner's existing Vercel-linked repositories. Use the requested Chrome/GitHub Desktop flow, not new passwords or personal-access tokens. No account settings were changed.

A future first Vercel upload must target a preview, with its privacy controls verified. Do not use an import flow that automatically publishes the first main-branch deployment to production. Source/data uploads and production publication remain gated by the owner's explicit approval of this manifest and destination.

Preview tooling: Vercel CLI 68.6.0 is installed only under ignored `work/release-tools`, with its own lockfile; no global installation is required. Official documentation confirms CLI deployments without `--prod` target preview: https://vercel.com/docs/deployments/environments . Authentication/upload is deferred until approval. GitHub Desktop now has the relocated local checkout; both the connector and shell CLI have different identities and must not be used for publication under the proposed account.
