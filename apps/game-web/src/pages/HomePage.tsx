import { Link } from "react-router-dom";

export default function HomePage() {
  return (
    <main className="home">
      <section className="hero">
        <div className="logo" aria-hidden="true">LQ</div>
        <h1>LifeQuest</h1>
        <p className="tagline">The School of Life · Learn life. Play life. Master life.</p>
        <p className="lede">
          An adventure city where children explore, complete quests and practise maths, science and
          life skills. No chat with strangers, no ads, no purchases that change learning.
        </p>
        <div className="cta">
          <Link className="btn btn-primary btn-lg" to="/parent">Parent sign in</Link>
        </div>
        <p className="muted small">Children play once a grown-up has signed in and started a session for them.</p>
      </section>
      <section className="features" aria-label="What is inside">
        <article><h3>Central City</h3><p>Walk, run and jump through a friendly city with a park, library, market and science centre.</p></article>
        <article><h3>Quests with Lumi</h3><p>Lumi offers curated hints. Every step is checked by the game, and a wrong answer never costs stars.</p></article>
        <article><h3>Your progress</h3><p>See what your child learned, export their data, or delete it at any time.</p></article>
      </section>
    </main>
  );
}
