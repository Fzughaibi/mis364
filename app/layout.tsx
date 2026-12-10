import type { Metadata } from "next";
import { Noto_Sans_Arabic } from "next/font/google";
import "./globals.css";

const noto = Noto_Sans_Arabic({ subsets: ["arabic"], weight: ["400", "500", "600", "700"], variable: "--font-noto" });

export const metadata: Metadata = {
  title: "وافي | قبول طلبات التمويل الشخصي",
  description: "منصة تعليمية قائمة على القواعد تصدر قرارًا آليًا في طلب التمويل الشخصي وتشرح سببه.",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="ar" dir="rtl" className={noto.variable}>
      <body className="min-h-screen bg-sand text-ink antialiased">{children}</body>
    </html>
  );
}
