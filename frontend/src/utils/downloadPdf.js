export async function downloadPdf() {
  const canvases = Array.from(
    document.querySelectorAll("[data-log-canvas='true']"),
  );
  if (!canvases.length) return;
  const { jsPDF } = await import("jspdf");
  const pdf = new jsPDF({
    orientation: "landscape",
    unit: "pt",
    format: "letter",
  });
  canvases.forEach((canvas, index) => {
    if (index > 0) pdf.addPage();
    const image = canvas.toDataURL("image/png", 1.0);
    pdf.addImage(image, "PNG", 20, 20, 752, 552);
  });
  pdf.save("eld-log-sheets.pdf");
}
