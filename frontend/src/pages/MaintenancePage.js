import React from 'react';

const terminalLines = [
  { text: '> DIALOGIX v2.4.1', color: '#c8d6e5' },
  { text: '> Iniciando diagnóstico del sistema...', color: '#c8d6e5' },
  { text: '> Verificando servicios de backend...', color: '#c8d6e5' },
  { text: '> [ERROR] Conexión rechazada — backend offline', color: '#ff6b6b' },
  { text: '> [WARN]  Base de datos no disponible', color: '#ffd166' },
  { text: '> [WARN]  Servicios de IA desconectados', color: '#ffd166' },
  { text: '> Estado final: PROYECTO ARCHIVADO', color: '#a8ff78' },
];

export default function MaintenancePage() {
  return (
    <div style={styles.root}>
      <div style={styles.scanlines} aria-hidden="true" />

      <div style={styles.container}>
        <div style={styles.badge}>
          <span style={styles.badgeDot} />
          SISTEMA OFFLINE
        </div>

        <div style={styles.terminal}>
          <div style={styles.terminalHeader}>
            <span style={dot('#ff5f56')} />
            <span style={dot('#ffbd2e')} />
            <span style={dot('#27c93f')} />
            <span style={styles.terminalTitle}>dialogix — bash</span>
          </div>
          <div style={styles.terminalBody}>
            {terminalLines.map((line, idx) => (
              <div key={idx} style={{ ...styles.terminalLine, color: line.color }}>
                {line.text}
              </div>
            ))}
          </div>
        </div>

        <div style={styles.divider} />

        <h1 style={styles.heading}>
          <span style={styles.headingAccent}>Dialogix</span>
          <br />
          ha sido archivado
        </h1>

        <p style={styles.subtext}>
          Este proyecto fue desarrollado en 2024 como plataforma de atención al cliente
          con inteligencia artificial. Los servicios de backend, base de datos y modelos
          de IA han sido dados de baja.
        </p>

        <div style={styles.statusGrid}>
          <StatusItem label="Frontend" status="activo" ok />
          <StatusItem label="Backend API" status="offline" />
          <StatusItem label="Base de datos" status="offline" />
          <StatusItem label="Servicios IA" status="offline" />
        </div>

        <p style={styles.footnote}>
          Proyecto archivado · Sin fecha de reactivación · No se aceptan nuevos registros
        </p>
      </div>
    </div>
  );
}

function StatusItem({ label, status, ok = false }) {
  return (
    <div style={styles.statusItem}>
      <span style={{ ...styles.statusDot, background: ok ? '#27c93f' : '#ff5f56' }} />
      <span style={styles.statusLabel}>{label}</span>
      <span style={{ ...styles.statusValue, color: ok ? '#27c93f' : '#ff5f56' }}>
        {status}
      </span>
    </div>
  );
}

const dot = (color) => ({
  width: '12px',
  height: '12px',
  borderRadius: '50%',
  background: color,
  display: 'inline-block',
  opacity: 0.7,
});

const styles = {
  root: {
    minHeight: '100vh',
    background: '#090e17',
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'center',
    fontFamily: "'JetBrains Mono', 'Fira Code', 'Courier New', monospace",
    position: 'relative',
    overflow: 'hidden',
    padding: '24px 16px',
  },
  scanlines: {
    position: 'fixed',
    inset: 0,
    background:
      'repeating-linear-gradient(0deg, transparent, transparent 2px, rgba(0,0,0,0.18) 2px, rgba(0,0,0,0.18) 4px)',
    pointerEvents: 'none',
    zIndex: 10,
  },
  container: {
    width: '100%',
    maxWidth: '620px',
    position: 'relative',
    zIndex: 20,
  },
  badge: {
    display: 'inline-flex',
    alignItems: 'center',
    gap: '8px',
    background: 'rgba(255,95,86,0.12)',
    border: '1px solid rgba(255,95,86,0.35)',
    color: '#ff8080',
    fontSize: '11px',
    letterSpacing: '0.18em',
    padding: '5px 14px',
    borderRadius: '4px',
    marginBottom: '20px',
    textTransform: 'uppercase',
  },
  badgeDot: {
    width: '7px',
    height: '7px',
    borderRadius: '50%',
    background: '#ff5f56',
    display: 'inline-block',
    boxShadow: '0 0 6px #ff5f56',
  },
  terminal: {
    background: '#0d1520',
    border: '1px solid #1e2d42',
    borderRadius: '8px',
    overflow: 'hidden',
    marginBottom: '32px',
    boxShadow: '0 0 40px rgba(0,0,0,0.6)',
  },
  terminalHeader: {
    background: '#162033',
    padding: '10px 16px',
    display: 'flex',
    alignItems: 'center',
    gap: '7px',
    borderBottom: '1px solid #1e2d42',
  },
  terminalTitle: {
    color: '#4a5c74',
    fontSize: '12px',
    marginLeft: '8px',
    letterSpacing: '0.05em',
  },
  terminalBody: {
    padding: '18px 20px',
  },
  terminalLine: {
    fontSize: '13px',
    lineHeight: '1.9',
    whiteSpace: 'pre',
  },
  divider: {
    height: '1px',
    background: 'linear-gradient(90deg, transparent, #1e3a5f 30%, #2a5298 50%, #1e3a5f 70%, transparent)',
    marginBottom: '32px',
  },
  heading: {
    fontSize: 'clamp(28px, 5vw, 42px)',
    fontWeight: 700,
    color: '#e8f0fe',
    lineHeight: 1.2,
    margin: '0 0 20px 0',
    letterSpacing: '-0.02em',
  },
  headingAccent: {
    color: '#4d9de0',
    fontStyle: 'italic',
  },
  subtext: {
    fontSize: '14px',
    color: '#5a7a9a',
    lineHeight: 1.8,
    margin: '0 0 28px 0',
    borderLeft: '3px solid #1e3a5f',
    paddingLeft: '16px',
  },
  statusGrid: {
    display: 'grid',
    gridTemplateColumns: '1fr 1fr',
    gap: '10px',
    marginBottom: '28px',
  },
  statusItem: {
    display: 'flex',
    alignItems: 'center',
    gap: '10px',
    background: '#0d1520',
    border: '1px solid #1a2a3a',
    borderRadius: '6px',
    padding: '10px 14px',
  },
  statusDot: {
    width: '8px',
    height: '8px',
    borderRadius: '50%',
    flexShrink: 0,
  },
  statusLabel: {
    color: '#4a6a8a',
    fontSize: '12px',
    flex: 1,
  },
  statusValue: {
    fontSize: '11px',
    letterSpacing: '0.05em',
    textTransform: 'uppercase',
  },
  footnote: {
    fontSize: '11px',
    color: '#2a3a4a',
    letterSpacing: '0.08em',
    textAlign: 'center',
    textTransform: 'uppercase',
  },
};
