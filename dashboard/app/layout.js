import "./globals.css";

export const metadata = {
  title: "skidl-spec2circuit — circuit benchmark",
  description: "Spec-to-circuit benchmark: SKiDL/ngspice circuits graded against quantitative specs.",
};

export default function RootLayout({ children }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
