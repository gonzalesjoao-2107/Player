import type { Metadata } from "next";
import type { ReactNode } from "react";
import { PrefsProvider } from "@/components/Prefs";
import "./globals.css";

export const metadata: Metadata = { title: "Moderniza.AI" };

// aplica o tema salvo antes da primeira pintura, evitando o flash
const themeScript = `try{var v=localStorage.getItem("moderniza.theme");if(v!=="light"&&v!=="dark")v=matchMedia("(prefers-color-scheme: dark)").matches?"dark":"light";document.documentElement.dataset.theme=v}catch(e){}`;

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="pt-BR" suppressHydrationWarning>
      <head>
        <script dangerouslySetInnerHTML={{ __html: themeScript }} />
      </head>
      <body>
        <PrefsProvider>{children}</PrefsProvider>
      </body>
    </html>
  );
}
