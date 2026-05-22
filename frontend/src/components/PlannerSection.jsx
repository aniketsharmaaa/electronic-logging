import React from "react";
import TripMap from "./TripMap";
import Field from "./Field";
import SummaryItem from "./SummaryItem";

export default function PlannerSection({
  form,
  errors,
  updateField,
  handleSubmit,
  loading,
  apiError,
  trip,
  totalOnDuty,
}) {
  return (
    <section className="mx-auto grid max-w-7xl gap-4 px-4 py-4 lg:grid-cols-[380px_1fr]">
      <aside className="space-y-4">
        <form
          onSubmit={handleSubmit}
          className="rounded-md border border-zinc-800 bg-black text-white p-4 shadow-sm"
        >
          <div className="space-y-4">
            <Field
              label="Current Location"
              value={form.current_location}
              error={errors.current_location}
              onChange={(value) => updateField("current_location", value)}
              placeholder="Chicago, IL"
            />
            <Field
              label="Pickup Location"
              value={form.pickup_location}
              error={errors.pickup_location}
              onChange={(value) => updateField("pickup_location", value)}
              placeholder="St. Louis, MO"
            />
            <Field
              label="Dropoff Location"
              value={form.dropoff_location}
              error={errors.dropoff_location}
              onChange={(value) => updateField("dropoff_location", value)}
              placeholder="Dallas, TX"
            />
            <Field
              label="Current Cycle Used"
              type="number"
              min="0"
              max="70"
              step="0.25"
              value={form.current_cycle_used}
              error={errors.current_cycle_used}
              onChange={(value) => updateField("current_cycle_used", value)}
              placeholder="22.5"
            />
          </div>
          <button
            type="submit"
            disabled={loading}
            className="mt-5 flex w-full items-center justify-center gap-2 rounded-md bg-green-500 px-4 py-3 font-semibold text-black hover:text-white transition hover:bg-green-600 disabled:cursor-not-allowed disabled:opacity-70"
          >
            {loading ? (
              <svg className="h-5 w-5 animate-spin" aria-hidden="true" />
            ) : (
              <svg className="h-5 w-5" aria-hidden="true" />
            )}
            {loading ? "Calculating your route..." : "Plan Trip"}
          </button>
          {apiError && (
            <p className="mt-3 rounded-md border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-700">
              {apiError}
            </p>
          )}
        </form>

        <div className="rounded-md border border-zinc-800 bg-black p-4 shadow-sm">
          <h2 className="text-sm font-semibold uppercase tracking-wide text-white">
            Trip Summary
          </h2>
          {trip ? (
            <dl className="mt-3 grid grid-cols-2 gap-3 text-sm">
              <SummaryItem label="Miles" value={trip.route.total_miles} />
              <SummaryItem
                label="Drive hours"
                value={trip.route.total_drive_hours}
              />
              <SummaryItem label="Log days" value={trip.log_sheets.length} />
              <SummaryItem
                label="On-duty hours"
                value={totalOnDuty.toFixed(2)}
              />
            </dl>
          ) : (
            <p className="mt-3 text-sm text-zinc-300">
              Enter trip details to calculate route, stops, and ELD logs.
            </p>
          )}
        </div>
      </aside>

      <section className="overflow-hidden rounded-md border border-slate-200 bg-white shadow-sm">
        <TripMap trip={trip} />
      </section>
    </section>
  );
}
