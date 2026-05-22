import React, { useMemo, useState } from "react";
import { Download, Loader2, Route } from "lucide-react";
import { planTrip } from "./api";
import Header from "./components/Header";
import PlannerSection from "./components/PlannerSection";
import LogSheets from "./components/LogSheets";
import { downloadPdf as downloadPdfUtil } from "./utils/downloadPdf";

const initialForm = {
  current_location: "",
  pickup_location: "",
  dropoff_location: "",
  current_cycle_used: "",
};

function validate(form) {
  const errors = {};
  if (!form.current_location.trim())
    errors.current_location = "Current location is required.";
  if (!form.pickup_location.trim())
    errors.pickup_location = "Pickup location is required.";
  if (!form.dropoff_location.trim())
    errors.dropoff_location = "Dropoff location is required.";
  const cycle = Number(form.current_cycle_used);
  if (
    form.current_cycle_used === "" ||
    Number.isNaN(cycle) ||
    cycle < 0 ||
    cycle > 70
  ) {
    errors.current_cycle_used = "Enter cycle hours from 0 to 70.";
  }
  return errors;
}

export default function App() {
  const [form, setForm] = useState(initialForm);
  const [errors, setErrors] = useState({});
  const [trip, setTrip] = useState(null);
  const [activeLogIndex, setActiveLogIndex] = useState(0);
  const [loading, setLoading] = useState(false);
  const [apiError, setApiError] = useState("");

  const activeLog = trip?.log_sheets?.[activeLogIndex];
  const totalOnDuty = useMemo(() => {
    if (!trip?.log_sheets) return 0;
    return trip.log_sheets.reduce(
      (sum, day) => sum + day.totals.driving + day.totals.on_duty_not_driving,
      0,
    );
  }, [trip]);

  async function handleSubmit(event) {
    event.preventDefault();
    const nextErrors = validate(form);
    setErrors(nextErrors);
    setApiError("");
    if (Object.keys(nextErrors).length) return;

    setLoading(true);
    try {
      const data = await planTrip({
        ...form,
        current_cycle_used: Number(form.current_cycle_used),
      });
      setTrip(data);
      setActiveLogIndex(0);
    } catch (error) {
      setApiError(error.message);
    } finally {
      setLoading(false);
    }
  }

  function updateField(field, value) {
    setForm((current) => ({ ...current, [field]: value }));
  }

  const downloadPdf = downloadPdfUtil;

  return (
    <main className="min-h-screen bg-black text-slate-900">
      <Header />

      <PlannerSection
        form={form}
        errors={errors}
        updateField={updateField}
        handleSubmit={handleSubmit}
        loading={loading}
        apiError={apiError}
        trip={trip}
        totalOnDuty={totalOnDuty}
      />

      {trip && (
        <section className="mx-auto max-w-7xl px-4 pb-8">
          <LogSheets
            trip={trip}
            activeLogIndex={activeLogIndex}
            setActiveLogIndex={setActiveLogIndex}
            downloadPdf={downloadPdf}
          />
        </section>
      )}
    </main>
  );
}
