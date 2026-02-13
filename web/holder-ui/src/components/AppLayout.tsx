import Logos from "../assets/Logos.png";

export function AppLayout({
  title,
  children,
  footerLeft,
  footerRight,
}: {
  title: string;
  children: React.ReactNode;
  footerLeft: string;
  footerRight: string;
}) {
  return (
    <div style={styles.page}>
      <header style={styles.header}>
        <img src={Logos} alt="Logos INAOE / SECIHTI / MCTS" style={styles.logos} />
      </header>

      <main style={styles.main}>
        <div style={styles.container}>
          <h1 style={styles.h1}>{title}</h1>
          {children}
        </div>
      </main>

      <footer style={styles.footer}>
        <div style={styles.footerInner}>
          <div style={styles.footerText}>{footerLeft}</div>
          <div style={styles.footerText}>{footerRight}</div>
        </div>
      </footer>
    </div>
  );
}

const styles: Record<string, React.CSSProperties> = {
  page: {
    minHeight: "100vh",
    display: "flex",
    flexDirection: "column",
    background: "#f4f6f9",
    color: "#0b0f1a",
    fontFamily: "Arial, sans-serif",
  },
header: {
  background: "#ffffff",
  borderBottom: "1px solid #e5e7eb",
  padding: "10px 16px",
  display: "flex",
  justifyContent: "center",
},
logos: {
  maxWidth: 900,
  width: "40%",
  height: "auto",
  objectFit: "contain",
  },
  main: {
    flex: 1,
    display: "flex",
    justifyContent: "center",
    padding: "18px 16px 24px 16px",
  },
  container: {
    width: "100%",
    maxWidth: 1100,
  },
  h1: {
    margin: "8px 0 16px 0",
    fontSize: 34,
    fontWeight: 800,
    letterSpacing: 0.2,
  },
  footer: {
  borderTop: "1px solid #e5e7eb",
  background: "#ffffff",
  padding: "10px 16px",
  },
  footerInner: {
    maxWidth: 1100,
    margin: "0 auto",
    display: "flex",
    justifyContent: "space-between",
    gap: 12,
    flexWrap: "wrap",
  },
 footerText: {
  fontSize: 13,
  color: "#6b7280",
  },
};
