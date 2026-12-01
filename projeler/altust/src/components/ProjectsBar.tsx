import { tr } from "@/i18n/tr";

/**
 * "NBA Projeleri" bar: the same floating menu as on the Üçlük Devrimi and Fantezi sites. The app
 * is served at nba-ppg-tahmin.vercel.app/altust, so the other projects are plain links on that
 * domain; next/link would prefix them with the /altust base path.
 */
export function ProjectsBar() {
  return (
    <nav className="nba-cubuk" aria-label={tr.portal.label}>
      <a className="nba-logo" href={tr.portal.homeHref}>
        <span className="nba-top" aria-hidden="true" />
        <span className="nba-logo-metin">{tr.portal.label}</span>
      </a>
      <div className="nba-linkler">
        {tr.portal.links.map((link) => (
          <a
            key={link.href}
            href={link.href}
            aria-current={link.current ? "page" : undefined}
          >
            {link.label}
          </a>
        ))}
      </div>
    </nav>
  );
}
