// Client-style demos with a page on the site and a live build in public/demos/.
export interface Demo {
  href: string;
  name: string;
  line: string;
  stack: string;
  thumb: string;
}

export const demos: Demo[] = [
  {
    href: '/work/garage/',
    name: 'Бокс, a repair shop’s paper book on a phone',
    line: 'Clients, cars, repair history, work orders and service reminders for a car repair shop that still keeps a paper book.',
    stack: 'Web app for phones, React and TypeScript. In Ukrainian.',
    thumb: '/work/garage/today.webp',
  },
  {
    href: '/work/field-test/',
    name: 'Field Test, reports from the job site',
    line: 'A step-by-step test form with live pass and fail, photos, a signature, an offline outbox and a PDF report, for technicians who test equipment on site.',
    stack: 'Flutter, built for iPhone and Android.',
    thumb: '/work/field-test/today.webp',
  },
];
