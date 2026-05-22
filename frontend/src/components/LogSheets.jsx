import React from "react";
import { Download } from "lucide-react";
import ELDLogCanvas from "./ELDLogCanvas";

export default function LogSheets({
  trip,
  activeLogIndex,
  setActiveLogIndex,
  downloadPdf,
}) {
  const activeLog = trip?.log_sheets?.[activeLogIndex];

  return (
    <section className="mx-auto max-w-7xl px-4 pb-8">
      <div className="mb-3 flex flex-wrap items-center justify-between gap-3 bg-zinc-900 px-4 py-3 rounded-md">
        <div>
          <h2 className="text-lg font-semibold text-white">Daily Log Sheets</h2>
          <p className="text-sm text-zinc-300">
            Day {activeLogIndex + 1} of {trip.log_sheets.length}
          </p>
        </div>
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={() => setActiveLogIndex((index) => Math.max(0, index - 1))}
            disabled={activeLogIndex === 0}
            className="rounded-md border border-zinc-800 bg-zinc-900 px-3 py-2 text-sm text-white font-medium disabled:opacity-50"
          >
            Prev
          </button>
          <button
            type="button"
            onClick={() =>
              setActiveLogIndex((index) =>
                Math.min(trip.log_sheets.length - 1, index + 1),
              )
            }
            disabled={activeLogIndex === trip.log_sheets.length - 1}
            className="rounded-md border border-zinc-800 bg-zinc-900 px-3 py-2 text-sm text-white font-medium disabled:opacity-50"
          >
            Next
          </button>
          <button
            type="button"
            onClick={downloadPdf}
            className="flex items-center gap-2 rounded-md bg-green-500 hover:bg-green-600 px-3 py-2 text-sm font-semibold text-black"
          >
            <Download className="h-4 w-4" aria-hidden="true" />
            Download PDF
          </button>
        </div>
      </div>

      <div className="overflow-x-auto w-full rounded-md border border-slate-200 bg-white p-3 shadow-sm">
        {activeLog && <ELDLogCanvas day={activeLog} exportable={false} />}
        <div className="hidden">
          {trip.log_sheets.map((day) => (
            <ELDLogCanvas key={`pdf-${day.day_number}`} day={day} />
          ))}
        </div>
      </div>
    </section>
  );
}
