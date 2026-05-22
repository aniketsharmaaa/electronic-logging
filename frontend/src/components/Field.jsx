import React from "react";

export default function Field({ label, error, onChange, ...props }) {
  return (
    <label className="block">
      <span className="text-sm font-medium text-white">{label}</span>
      <input
        {...props}
        onChange={(event) => onChange(event.target.value)}
        className="mt-1 w-full rounded-md border border-zinc-800 bg-zinc-900 px-3 py-2 text-sm outline-none transition focus:border-black focus:ring-2 focus:ring-black placeholder:text-zinc-500"
      />
      {error && (
        <span className="mt-1 block text-xs text-red-600">{error}</span>
      )}
    </label>
  );
}
