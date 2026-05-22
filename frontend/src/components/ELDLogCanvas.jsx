import React, { useEffect, useRef } from "react";

const GRID_WIDTH = 690;
const GRID_OFFSET_X = 60;
const GRID_OFFSET_Y = 190;
const ROW_HEIGHT = 40;
const LINE_THICKNESS = 3;
const ROWS = [
  ["off_duty", "Off Duty"],
  ["sleeper_berth", "Sleeper Berth"],
  ["driving", "Driving"],
  ["on_duty_not_driving", "On Duty (Not Driving)"],
];

function xForHour(hour) {
  return GRID_OFFSET_X + (hour / 24) * GRID_WIDTH;
}

function yForStatus(status) {
  const index = ROWS.findIndex(([key]) => key === status);
  return GRID_OFFSET_Y + index * ROW_HEIGHT + ROW_HEIGHT / 2;
}

function formatHours(value) {
  return Number(value || 0).toFixed(2);
}

function displayDate(isoDate) {
  const [year, month, day] = isoDate.split("-");
  return `${month}/${day}/${year}`;
}

export default function ELDLogCanvas({ day, exportable = true }) {
  const ref = useRef(null);

  useEffect(() => {
    const canvas = ref.current;
    const ctx = canvas.getContext("2d");
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    ctx.fillStyle = "#ffffff";
    ctx.fillRect(0, 0, canvas.width, canvas.height);

    ctx.strokeStyle = "#1a2744";
    ctx.fillStyle = "#1a2744";
    ctx.lineWidth = 1;
    ctx.font = "bold 20px Arial";
    ctx.fillText("Driver's Daily Log", 60, 36);

    ctx.font = "12px Arial";
    const headerFields = [
      [`Date: ${displayDate(day.date)}`, 60, 70],
      [`Total miles driving today: ${day.total_miles_today}`, 300, 70],
      ["Truck/tractor number: TRUCK-001", 560, 70],
      ["Carrier: ABC Trucking", 60, 100],
      ["Main office address: 100 Logistics Way, Omaha, NE", 300, 100],
      ["Driver signature: __________________________", 60, 130],
      ["Co-driver: __________________", 430, 130],
      ["24-hour period starting time: Midnight", 650, 130],
    ];
    headerFields.forEach(([text, x, y]) => ctx.fillText(text, x, y));

    ctx.font = "11px Arial";
    // Measure labels and reserve a left column so they don't overflow into the grid
    const labelPadding = 12;
    const maxLabelWidth = Math.max(
      ...ROWS.map(([, label]) => ctx.measureText(label).width),
    );
    const labelColumnWidth = maxLabelWidth + labelPadding;
    const gridOffsetXLocal = labelColumnWidth + 20; // space between labels and grid
    const rightMargin = 300; // reserve space for totals/remarks on the right
    const gridWidthLocal = Math.min(
      GRID_WIDTH,
      Math.max(200, canvas.width - gridOffsetXLocal - rightMargin),
    );

    ROWS.forEach(([, label], index) => {
      const y = GRID_OFFSET_Y + index * ROW_HEIGHT;
      ctx.strokeRect(gridOffsetXLocal, y, gridWidthLocal, ROW_HEIGHT);
      ctx.fillText(label, 10, y + 24);
    });

    const xForHourLocal = (hour) =>
      gridOffsetXLocal + (hour / 24) * gridWidthLocal;

    for (let hour = 0; hour <= 24; hour += 1) {
      const x = xForHourLocal(hour);
      const major = [0, 3, 6, 9, 12, 15, 18, 21, 24].includes(hour);
      ctx.beginPath();
      ctx.moveTo(x, GRID_OFFSET_Y);
      ctx.lineTo(x, GRID_OFFSET_Y + ROW_HEIGHT * 4);
      ctx.strokeStyle = major ? "#64748b" : "#cbd5e1";
      ctx.lineWidth = major ? 1.2 : 0.6;
      ctx.stroke();
      if (hour < 24) {
        ctx.fillStyle = "#1a2744";
        ctx.fillText(
          hour === 0 ? "Mid" : hour === 12 ? "Noon" : String(hour),
          x - 8,
          GRID_OFFSET_Y - 10,
        );
      }
    }

    ctx.strokeStyle = "#111827";
    ctx.lineWidth = LINE_THICKNESS;
    ctx.lineCap = "square";
    day.segments.forEach((segment, index) => {
      const y = yForStatus(segment.status);
      const startX = xForHourLocal(segment.start_hour);
      const endX = xForHourLocal(segment.end_hour);
      ctx.beginPath();
      ctx.moveTo(startX, y);
      ctx.lineTo(endX, y);
      ctx.stroke();

      const next = day.segments[index + 1];
      if (next) {
        const nextY = yForStatus(next.status);
        ctx.beginPath();
        ctx.moveTo(endX, y);
        ctx.lineTo(endX, nextY);
        ctx.stroke();
      }
    });

    ctx.lineWidth = 1;
    ctx.strokeStyle = "#1a2744";
    ctx.fillStyle = "#1a2744";
    ctx.font = "12px Arial";
    const totalsX = gridOffsetXLocal + gridWidthLocal + 20;
    ctx.fillText("Totals", totalsX, GRID_OFFSET_Y - 10);
    ROWS.forEach(([key, label], index) => {
      const y = GRID_OFFSET_Y + index * ROW_HEIGHT + 24;
      ctx.fillText(`${label}: ${formatHours(day.totals[key])}`, totalsX, y);
    });

    ctx.font = "bold 13px Arial";
    ctx.fillText("Remarks", 60, 390);
    ctx.font = "11px Arial";
    day.remarks.slice(0, 16).forEach((remark, index) => {
      ctx.fillText(remark, 60, 415 + index * 18);
    });
  }, [day]);

  return (
    <canvas
      ref={ref}
      data-log-canvas={exportable ? "true" : undefined}
      width="1080"
      height="720"
      className="w-full max-w-full border border-slate-300 bg-white shadow-sm"
      aria-label={`ELD log sheet day ${day.day_number}`}
    />
  );
}
