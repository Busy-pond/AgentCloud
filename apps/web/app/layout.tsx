import type { Metadata } from "next";
import "./globals.css";
import PageTransition from "@/components/ui/pagetrans";

export const metadata: Metadata = {
  title: "AgentCloud",
  description:
    "Analyze repositories, explore AI-powered fixes, and manage deployments with AgentCloud.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className="dark" data-scroll-behavior="smooth">
      <head>
        <link rel="preconnect" href="https://fonts.googleapis.com" />
        <link rel="preconnect" href="https://fonts.gstatic.com" crossOrigin="anonymous" />
        <link
          rel="stylesheet"
          href="https://fonts.googleapis.com/css2?family=Libre+Caslon+Text:ital,wght@1,400;1,700&display=swap"
        />
      </head>
      <body className="min-h-screen bg-[#090a0d] text-white antialiased">
        <PageTransition>{children}</PageTransition>
      </body>
    </html>
  );
}