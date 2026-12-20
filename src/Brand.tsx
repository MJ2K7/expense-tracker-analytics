export function Brand({href = '#home'}: {href?: string}) {
  return <a href={href} className="brand" aria-label="Savingwise home">
    <img alt="" width="38" height="38" src="/mark.svg" />Savingwise
  </a>
}

export function Flight() {
  return <div className="flight" aria-hidden="true">
    <div className="ship">
      <img src="/launch.webp" alt="" width="1536" height="1024" />
      <span className="engine" />
      <span className="flare f1" /><span className="flare f2" /><span className="flare f3" />
      <span className="streak" /><span className="streak second" />
    </div>
  </div>
}