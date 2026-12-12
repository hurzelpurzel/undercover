import { useEffect, useState } from "react";

import { fetchInstructions } from "../api";

export function InstructionsPage() {
  const [instructions, setInstructions] = useState("");

  useEffect(() => {
    let active = true;

    async function load() {
      const text = await fetchInstructions();
      if (active) {
        setInstructions(text);
      }
    }

    void load();
    return () => {
      active = false;
    };
  }, []);

  return (
    <section>
      <header className="page-heading">
        <h1>Agent instructions</h1>
        <p>Read only</p>
      </header>
      <p className="lede">
        The UnderCover Agent reads its instructions from the backend each time
        it works a claim.
      </p>
      <div className="panel">
        <pre className="instructions">{instructions}</pre>
      </div>
    </section>
  );
}
