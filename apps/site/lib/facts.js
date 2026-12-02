// Product and pricing facts live in ONE place so every page says the same thing.

export const facts = {
  pricing: {
    publicPriceList: false,
    headline: "Pricing is set with design partners after a pilot.",
    pilot:
      "Design partners run the pilot at no charge while the matcher is validated on their own anonymised files.",
    afterPilot:
      "After the pilot, billing is intended to be a per-firm subscription, billed per client or per client-month. The final basis is confirmed in writing before any charge.",
    nonePublished:
      "There is no public price list yet, so no page on this site quotes a number.",
  },
  product: {
    inputs: "GSTR-2B JSON, a purchase register (CSV or XLSX), and an IMS download",
    outputs:
      "CSV exports for the working papers, plus an IMS action sheet as CSV or JSON",
    matching:
      "Deterministic matching by supplier GSTIN, normalised invoice number, date and tax heads; no language model decides a match.",
    dataLocation:
      "The workspace, its uploads and its audit trail live in this browser on your device. The compute service parses and matches records and stores nothing.",
    doesNot:
      "It never files a return, never submits to the GST portal, and never decides whether a credit is legally admissible.",
  },
};
