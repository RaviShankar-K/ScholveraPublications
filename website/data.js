// Scholvera catalogue — sourced from live Pothi listings (store.pothi.com)
window.SCHOLVERA = {
  brand: {
    name: "Scholvera",
    publisher: "Scholvera Publications",
    email: "scholvera.books@gmail.com",
    tagline: "Plan better. Revise smarter. Analyze deeper. Perform stronger.",
    author: "Ravi Karanam",
    authorBio:
      "GATE 2017 topper and M.Tech graduate from IIT Bombay. Every workbook is designed from personal preparation experience — built to help serious aspirants replace scattered effort with a structured, data-driven revision system.",
    storefront: "https://store.pothi.com/search/?q=Ravi+Karanam",
  },

  series: {
    pyq: {
      code: "I",
      name: "Revision Tracker & PYQ Mastery",
      phase: "Months 1–8 · Foundation",
      blurb:
        "Solving previous-year questions is the single highest-leverage GATE strategy — but only with structure. Track the syllabus, analyse PYQs topic by topic, log every error, and keep formulas within reach.",
      pillars: ["Master syllabus dashboard", "Topic-wise PYQ analysis", "Error logging", "Formula quick-reference", "Monthly review"],
    },
    error: {
      code: "II",
      name: "Revision Tracker & Error Analysis",
      phase: "Full cycle · Complete system",
      blurb:
        "The end-to-end preparation instrument. Everything in the foundation workbook, extended with mock analytics, multi-cycle revision planning, and rank progress monitoring — one book for the entire attempt.",
      pillars: ["Syllabus tracking", "PYQ analysis", "Revision planning", "Mock test analytics", "Formula review", "AIR progress monitoring"],
    },
    sprint: {
      code: "III",
      name: "Mock Analytics & Final Sprint",
      phase: "Final 90 days · Peak",
      blurb:
        "The endgame. Convert mock scores into diagnosis: which traps repeat, where the marks leak, what the last ninety days must contain, and how to walk in on exam day already rehearsed.",
      pillars: ["Mock score analysis", "Exam trap catalogue", "AIR progress", "90-day sprint planner", "Exam-day readiness"],
    },
  },

  exams: [
    { id: "gate-cs", name: "GATE CS", full: "Computer Science & Information Technology", glyph: "⌘" },
    { id: "gate-ec", name: "GATE EC", full: "Electronics & Communication Engineering", glyph: "∿" },
    { id: "gate-ee", name: "GATE EE", full: "Electrical Engineering", glyph: "⚡" },
    { id: "gate-da", name: "GATE DA", full: "Data Science & Artificial Intelligence", glyph: "◈" },
    { id: "iit-jee", name: "IIT JEE", full: "Joint Entrance Examination — Main & Advanced", glyph: "△" },
  ],

  books: [
    { exam: "gate-cs", series: "pyq",    title: "GATE CS Revision Tracker & PYQ Mastery System",   subtitle: "GATE CS 2027 Study Planner | Subject-wise PYQ Tracker, Syllabus Dashboard, Error Log & Revision Workbook for Computer Science Engineering", price: 399, pages: 76,  isbn: "9798903304448", sku: "SKU42153", url: "https://store.pothi.com/book/ravi-karanam-gate-cs-revision-tracker-pyq-mastery-system/" },
    { exam: "gate-cs", series: "error",  title: "GATE CS Revision Tracker & Error Analysis System", subtitle: "The Complete Workbook for Syllabus Tracking, PYQ Analysis, Revision Planning, Mock Test Analytics, Formula Review, and AIR Progress Monitoring", price: 749, pages: 169, isbn: "9798903303892", sku: "SKU41423", url: "https://store.pothi.com/book/scholvera-publications-gate-cs-revision-tracker-error-analysis-system/" },
    { exam: "gate-cs", series: "sprint", title: "GATE CS Mock Analytics & Final Sprint System",    subtitle: "GATE CS 2027 Mock Test Tracker | Score Analysis, AIR Progress, 90-Day Sprint Planner & Final Countdown Workbook for Computer Science Engineering", price: 399, pages: 62,  isbn: "9798903304431", sku: "SKU42050", url: "https://store.pothi.com/book/ravi-karanam-gate-cs-mock-analytics-final-sprint-system/" },

    { exam: "gate-ec", series: "pyq",    title: "GATE EC Revision Tracker & PYQ Mastery System",   subtitle: "The Complete GATE EC Preparation Workbook: Syllabus Tracking, PYQ Analysis, Error Logging, Formula Revision, and Topic-Wise Progress Tracking", price: 399, pages: 87,  isbn: "9798903304127", sku: "SKU42199", url: "https://store.pothi.com/book/ravi-karanam-gate-ec-revision-tracker-pyq-mastery-system/" },
    { exam: "gate-ec", series: "error",  title: "GATE EC Revision Tracker & Error Analysis System", subtitle: "The Complete GATE EC Preparation Workbook: Syllabus Tracking, PYQ Analysis, Revision Planning, Formula Mastery, Mock Test Analytics, Error Analysis, and AIR Tracking", price: 749, pages: 189, isbn: "9798903304110", sku: "SKU42203", url: "https://store.pothi.com/book/ravi-karanam-gate-ec-revision-tracker-error-analysis-system/" },
    { exam: "gate-ec", series: "sprint", title: "GATE EC Mock Analytics & Final Sprint System",    subtitle: "The Complete GATE EC Mock Test Analysis Workbook: Mock Analytics, AIR Tracking, Revision Planning, Final 90-Day Sprint Strategy, and Exam-Day Readiness", price: 399, pages: 67,  isbn: "9798903304134", sku: "SKU42198", url: "https://store.pothi.com/book/ravi-karanam-gate-ec-mock-analytics-final-sprint-system/" },

    { exam: "gate-ee", series: "pyq",    title: "GATE EE Revision Tracker & PYQ Mastery System",   subtitle: "GATE EE 2027 Study Planner | Subject-wise PYQ Tracker, Syllabus Dashboard, Formula Quick-Reference, Error Log & Revision Workbook for Electrical Engineering", price: 399, pages: 86,  isbn: "9798903304004", sku: "SKU42157", url: "https://store.pothi.com/book/ravi-karanam-gate-ee-revision-tracker-pyq-mastery-system/" },
    { exam: "gate-ee", series: "sprint", title: "GATE EE Mock Analytics & Final Sprint System",    subtitle: "GATE EE 2027 Mock Test Tracker | Score Analysis, EE Exam Traps, AIR Progress, 90-Day Sprint Planner & Final Countdown Workbook for Electrical Engineering", price: 399, pages: 66,  isbn: "9798903304424", sku: "SKU42138", url: "https://store.pothi.com/book/ravi-karanam-gate-ee-mock-analytics-final-sprint-system/" },

    { exam: "gate-da", series: "error",  title: "GATE DA Revision Tracker & Error Analysis System", subtitle: "The Complete Workbook for Syllabus Tracking, PYQ Analysis, Revision Planning, Mock Test Analytics, Formula Review, and AIR Progress Monitoring", price: 699, pages: 151, isbn: null, sku: "SKU42412", url: "https://store.pothi.com/book/ravi-karanam-gate-da-revision-tracker-error-analysis-system/" },

    { exam: "iit-jee", series: "error",  title: "IIT JEE Revision Tracker & Error Analysis System", subtitle: "The Complete Workbook for Syllabus Tracking, Formula & Reaction Mastery, PYQ Analysis, Revision Planning, Mock Test Analytics, Rank Progress Monitoring, and JEE Main & Advanced Preparation", price: 749, pages: 205, isbn: "9798903304912", sku: "SKU43054", url: "https://store.pothi.com/book/ravi-karanam-iit-jee-revision-tracker-error-analysis-system/" },
  ],

  // Roadmap — exams in the pipeline, not yet published
  roadmap: [
    { name: "UPSC Civil Services", note: "Prelims, Mains & Optional tracking", status: "In production" },
    { name: "NEET UG", note: "Physics · Chemistry · Biology error analytics", status: "In production" },
    { name: "CAT", note: "QA · VARC · DILR sectional systems", status: "Planned" },
    { name: "CFA Level I", note: "Ten-topic mastery framework", status: "Planned" },
  ],

  // Retail: Pothi is live. Marketplace links pending — placeholders surfaced as "also available".
  retail: {
    primary: { name: "Pothi", live: true },
    also: [
      { name: "Flipkart", live: false },
      { name: "Amazon.in", live: false },
    ],
  },
};
