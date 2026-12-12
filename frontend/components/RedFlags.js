"use client";

import { useState } from "react";
import { FLAGS, formatNumber } from "@/lib/display";
import Card from "./Card";

export default function RedFlags({ flags, onShowComments }) {
  const types = Object.keys(FLAGS);
  // Open the first type that has results.
  const [selected, setSelected] = useState(types.find((type) => flags.counts[type] > 0) || types[0]);
  const examples = flags.examples[selected];
  const generic = flags.generic_comments;

  return (
    <Card title="Red flags" note="Flags are risk signals, not proof. Please read the comments before you act.">
      <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
        {types.map((type) => (
          <button
            key={type}
            aria-pressed={selected === type}
            onClick={() => setSelected(type)}
            className={`cursor-pointer rounded-2xl border-2 p-4 text-left ${
              selected === type ? "border-sun-deep bg-yellow-50" : "border-line bg-white hover:bg-sky-wash"
            }`}
          >
            <span className="block text-2xl font-bold">{formatNumber(flags.counts[type])}</span>
            <span className="text-sm">{FLAGS[type].label}</span>
          </button>
        ))}
      </div>

      <p className="mt-4 text-sm text-soft">{FLAGS[selected].help}</p>
      {examples.length === 0 ? (
        <p className="mt-2 font-semibold">None found.</p>
      ) : (
        <>
          <ul className="mt-2 divide-y divide-line">
            {examples.map((example) => (
              <li key={example.row} className="py-3">
                <p className="break-words">{example.text.slice(0, 300)}</p>
                <p className="mt-1 text-sm text-soft">Comment #{example.row}. {example.reason}</p>
              </li>
            ))}
          </ul>
          <button className="button-light mt-2" onClick={() => onShowComments({ flag: selected })}>
            Show all {formatNumber(flags.counts[selected])}
          </button>
        </>
      )}

      {generic.total > 0 && (
        <p className="mt-5 rounded-2xl bg-sky-wash px-4 py-3 text-sm">
          For information: {formatNumber(generic.total)} short, common comments such as “{generic.examples[0].text}”
          repeat. That is normal, so they are not flagged.
        </p>
      )}
    </Card>
  );
}
