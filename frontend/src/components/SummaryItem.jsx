import React from "react";

export default function SummaryItem({ label, value }) {
  return (
    <div className="rounded-md bg-zinc-900 p-3">
      <dt className="text-xs uppercase tracking-wide text-green-500">
        {label}
      </dt>
      <dd className="mt-1 text-lg font-semibold text-white">{value}</dd>
    </div>
  );
}
