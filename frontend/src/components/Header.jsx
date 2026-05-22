import React from "react";
import { Route } from "lucide-react";

export default function Header() {
  return (
    <header className="border-b border-zinc-800 bg-black px-5 py-4 text-white">
      <div className="mx-auto flex max-w-7xl items-center justify-center gap-3">
        <Route className="h-7 w-7 text-safety" aria-hidden="true" />
        <div>
          <h1 className="text-xl font-semibold">ELD Trip Planner</h1>
          <p className="text-sm text-slate-200">
            HOS-aware route planning for property-carrying drivers
          </p>
        </div>
      </div>
    </header>
  );
}
