const links = [
  ["explore", "Explore", "/explore/"],
  ["investigations", "Investigations", "/investigations/"],
  ["evaluation", "Evaluation", "/evaluation/"],
  ["methodology", "Methodology", "/methodology/"],
] as const;
export default function SiteHeader({
  active,
}: {
  active: (typeof links)[number][0] | "home";
}) {
  return (
    <>
      <a className="skip" href="#main">
        Skip to analysis
      </a>
      <header>
        <div className="header-inner">
          <a className="brand" href="/" aria-label="LedgerLens home">
            LedgerLens
          </a>
          <nav aria-label="Main navigation">
            {links.map(([id, name, url]) => (
              <a
                key={id}
                href={url}
                aria-current={active === id ? "page" : undefined}
              >
                {name}
              </a>
            ))}
          </nav>
          <a className="github-link" href="https://github.com/Vinayk393/ledgerlens">
            GitHub
          </a>
        </div>
      </header>
    </>
  );
}
