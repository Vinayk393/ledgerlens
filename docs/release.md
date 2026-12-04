# Local release preparation

Status: unpublished. No repository push, remote preview upload or production deployment has occurred. Owner approval is required before source/data becomes public or production is published.

Proposed GitHub destination: `sk101-art/ledgerlens`, under the authenticated GitHub account. The repository has not been created or pushed. Visibility and creation require owner approval. No personal access token or password is needed; use the existing GitHub Desktop/browser sign-in.

Proposed Vercel destination: a new `ledgerlens` project under the owner's existing account, selected through the normal sign-in flow. No account/project has been created or billed. Verify a preview before production; show the actual preview URL and final production destination before approval. No URL is claimed to be reserved or available.

## Exact publication boundaries

The source repository includes Python/TypeScript source, locked dependencies, migrations, software tests, CI workflow, documentation, selected screenshots/walkthrough, and deliberately prepared static JSON artifacts. It excludes `data/`, `work/`, virtual environments, model weights, node_modules, caches, environment files, database volumes and rejected private model response fields.

The Vercel build uses repository root, framework preset Other (`framework: null`), `npm ci --prefix frontend`, `npm run build --prefix frontend`, and static output `frontend/out`. It creates no API functions, model connections, remote database or paid service dependency. Runtime inference remains local. The .vercelignore prevents unrelated raw/local data and backend/runtime files from entering a manual Vercel upload.

The static export contains only intended aggregate cells, bounded public complaint source fields, recorded actual tool traces/provenance, and inspectable evaluation artifacts. It never downloads the complete raw database into a browser. Snapshot limitations, unavailable narratives, nonrandom examples and unreviewed semantic labels remain visible. Every public artifact must match the release manifest after final build.

## Final approval package

Prepare a source file inventory and checksum manifest, public export byte totals, test results, screenshots at 390/768/1440px, recorded walkthrough, and outstanding review items. The owner reviews these concrete contents and destinations before any upload. After preview authorization, verify the hosted static site with local services off; production still requires separate explicit approval.

Evaluation human evidence-support review is outstanding. Automatic checks, recorded model runs and software CI must not be presented as reviewed full-task accuracy. A complete local experiment is a prerequisite for summary automatic-check counts. Incomplete workflow summaries are withheld.

Official build references checked during implementation: [Next.js static exports](https://nextjs.org/docs/app/guides/static-exports) and [Vercel static configuration](https://vercel.com/docs/project-configuration/vercel-json#framework). A local static build is verified separately from an unperformed hosted preview.

The repository-root package manifest declares Node 24 for Vercel; its build delegates to the separately locked frontend. The proposed source license is MIT (LICENSE); upstream data/dependency/model provenance is retained in NOTICE. These files remain part of the owner's concrete release review.
