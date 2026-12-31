import React from 'react';
import {
  Container,
  Typography,
  Box,
  Card,
  CardContent,
  Grid,
  Divider,
  List,
  ListItem,
  ListItemText,
  Alert,
} from '@mui/material';
import PrivacyTipIcon from '@mui/icons-material/PrivacyTip';
import SecurityIcon from '@mui/icons-material/Security';
import PolicyIcon from '@mui/icons-material/Policy';
import DataUsageIcon from '@mui/icons-material/DataUsage';

const PolicySection = ({ title, icon, children }) => (
  <Card sx={{ mb: 4, boxShadow: 2 }}>
    <CardContent>
      <Box sx={{ display: 'flex', alignItems: 'center', mb: 3 }}>
        {icon}
        <Typography variant="h4" component="h2" sx={{ ml: 2, fontWeight: 600 }}>
          {title}
        </Typography>
      </Box>
      {children}
    </CardContent>
  </Card>
);

function Privacy() {
  return (
    <Container maxWidth="lg" sx={{ mt: 4, mb: 4 }}>
      <Typography variant="h2" component="h1" gutterBottom sx={{ textAlign: 'center', mb: 2 }}>
        Política de Privacidad y Términos de Servicio
      </Typography>

      <Typography variant="h6" color="text.secondary" sx={{ textAlign: 'center', mb: 4 }}>
        Última actualización: {new Date('2025-09-04').toLocaleDateString('es-ES', { year: 'numeric', month: 'long', day: 'numeric' })}
      </Typography>

      <Alert severity="info" sx={{ mb: 4 }}>
        <Typography variant="body1">
          En DIALOGIX, estamos comprometidos con la protección de tu privacidad y garantizar la seguridad de tus datos.
          Esta política describe cómo recopilamos, usamos y protegemos tu información.
        </Typography>
      </Alert>

      <Grid container spacing={3}>
        <Grid item xs={12}>
          <PolicySection
            title="Política de Privacidad"
            icon={<PrivacyTipIcon color="primary" sx={{ fontSize: 40 }} />}
          >
            <Typography variant="h6" gutterBottom sx={{ mt: 2 }}>
              Información que Recopilamos
            </Typography>
            <List>
              <ListItem>
                <ListItemText
                  primary="Información de Cuenta"
                  secondary="Dirección de correo electrónico, nombre de usuario e información de tenant necesaria para proporcionar nuestro servicio"
                />
              </ListItem>
              <ListItem>
                <ListItemText
                  primary="Datos de Uso"
                  secondary="Métricas de conversación, tiempos de respuesta y datos de rendimiento del sistema para mejorar nuestro servicio"
                />
              </ListItem>
              <ListItem>
                <ListItemText
                  primary="Datos Técnicos"
                  secondary="Direcciones IP, información del navegador y datos del dispositivo para propósitos de seguridad y funcionalidad"
                />
              </ListItem>
            </List>

            <Typography variant="h6" gutterBottom sx={{ mt: 3 }}>
              Cómo Usamos tu Información
            </Typography>
            <List>
              <ListItem>
                <ListItemText
                  primary="Provisión del Servicio"
                  secondary="Para proporcionar, mantener y mejorar los servicios del chatbot DIALOGIX"
                />
              </ListItem>
              <ListItem>
                <ListItemText
                  primary="Comunicación"
                  secondary="Para enviarte notificaciones relacionadas con el servicio y comunicaciones de soporte"
                />
              </ListItem>
              <ListItem>
                <ListItemText
                  primary="Seguridad"
                  secondary="Para detectar, prevenir y responder a fraudes, abusos y problemas de seguridad"
                />
              </ListItem>
              <ListItem>
                <ListItemText
                  primary="Analítica"
                  secondary="Para analizar patrones de uso y mejorar el rendimiento de nuestro servicio"
                />
              </ListItem>
            </List>

            <Alert severity="success" sx={{ mt: 3 }}>
              <Typography variant="body2">
                <strong>NO hacemos lo siguiente:</strong>
                <br />
                • Vender tu información personal a terceros
                <br />
                • Compartir los datos de tus conversaciones con empresas externas
                <br />
                • Usar tus datos con fines publicitarios
                <br />
                • Acceder a tus conversaciones privadas sin consentimiento explícito
              </Typography>
            </Alert>
          </PolicySection>
        </Grid>

        <Grid item xs={12}>
          <PolicySection
            title="Protección de Datos y Seguridad"
            icon={<SecurityIcon color="success" sx={{ fontSize: 40 }} />}
          >
            <Typography variant="body1" paragraph>
              Implementamos medidas de seguridad estándar de la industria para proteger tus datos:
            </Typography>

            <List>
              <ListItem>
                <ListItemText
                  primary="Encriptación"
                  secondary="Todos los datos están encriptados en tránsito y en reposo utilizando protocolos estándar de la industria"
                />
              </ListItem>
              <ListItem>
                <ListItemText
                  primary="Controles de Acceso"
                  secondary="Controles de acceso estrictos aseguran que solo el personal autorizado pueda acceder a los sistemas"
                />
              </ListItem>
              <ListItem>
                <ListItemText
                  primary="Auditorías Regulares"
                  secondary="Realizamos auditorías de seguridad regulares y evaluaciones de vulnerabilidad"
                />
              </ListItem>
              <ListItem>
                <ListItemText
                  primary="Minimización de Datos"
                  secondary="Recopilamos solo los datos necesarios para proporcionar nuestros servicios"
                />
              </ListItem>
            </List>

            <Typography variant="h6" gutterBottom sx={{ mt: 3 }}>
              Retención de Datos
            </Typography>
            <Typography variant="body1" paragraph>
              Conservamos tus datos solo durante el tiempo necesario para proporcionar nuestros servicios o según lo requiera la ley.
              Puedes solicitar la eliminación de tu cuenta y los datos asociados en cualquier momento a través de nuestros canales de soporte.
            </Typography>
          </PolicySection>
        </Grid>

        <Grid item xs={12}>
          <PolicySection
            title="Términos de Servicio"
            icon={<PolicyIcon color="warning" sx={{ fontSize: 40 }} />}
          >
            <Typography variant="h6" gutterBottom>
              Uso Aceptable
            </Typography>
            <Typography variant="body1" paragraph>
              Al usar DIALOGIX, aceptas lo siguiente:
            </Typography>
            <List>
              <ListItem>
                <ListItemText
                  primary="Cumplimiento"
                  secondary="Usar el servicio en cumplimiento con todas las leyes y regulaciones aplicables"
                />
              </ListItem>
              <ListItem>
                <ListItemText
                  primary="Uso Responsable"
                  secondary="No usar el servicio para propósitos ilegales, dañinos o abusivos"
                />
              </ListItem>
              <ListItem>
                <ListItemText
                  primary="Directrices de Contenido"
                  secondary="Asegurar que el contenido procesado a través de nuestro servicio no viole derechos de propiedad intelectual"
                />
              </ListItem>
              <ListItem>
                <ListItemText
                  primary="Seguridad de la Cuenta"
                  secondary="Mantener la seguridad de las credenciales de tu cuenta y claves API"
                />
              </ListItem>
            </List>

            <Typography variant="h6" gutterBottom sx={{ mt: 3 }}>
              Disponibilidad del Servicio
            </Typography>
            <Typography variant="body1" paragraph>
              Aunque nos esforzamos por alta disponibilidad, DIALOGIX se proporciona "tal cual" sin garantías.
              Podemos suspender temporalmente el servicio para mantenimiento o actualizaciones con aviso razonable.
            </Typography>

            <Typography variant="h6" gutterBottom sx={{ mt: 3 }}>
              Limitación de Responsabilidad
            </Typography>
            <Typography variant="body1" paragraph>
              DIALOGIX no será responsable de ningún daño indirecto, incidental, especial o consecuente
              que surja del uso de nuestro servicio. Nuestra responsabilidad se limita al monto pagado por el servicio.
            </Typography>
          </PolicySection>
        </Grid>

        <Grid item xs={12}>
          <PolicySection
            title="Uso de Datos y Procesamiento de IA"
            icon={<DataUsageIcon color="info" sx={{ fontSize: 40 }} />}
          >
            <Typography variant="h6" gutterBottom>
              Uso del Modelo de IA
            </Typography>
            <Typography variant="body1" paragraph>
              DIALOGIX utiliza modelos de IA de Google Gemini para procesar conversaciones. Esto es lo que necesitas saber:
            </Typography>

            <List>
              <ListItem>
                <ListItemText
                  primary="Ubicación de Procesamiento"
                  secondary="Las conversaciones se procesan a través de los servicios de IA de Google de acuerdo con sus políticas de privacidad"
                />
              </ListItem>
              <ListItem>
                <ListItemText
                  primary="Flujo de Datos"
                  secondary="Tu clave API se conecta directamente a Google Gemini - no interceptamos ni almacenamos el contenido de las conversaciones"
                />
              </ListItem>
              <ListItem>
                <ListItemText
                  primary="Solo Metadatos"
                  secondary="Solo almacenamos metadatos de conversación (marcas de tiempo, tiempos de respuesta), no el contenido real de las conversaciones"
                />
              </ListItem>
            </List>

            <Typography variant="h6" gutterBottom sx={{ mt: 3 }}>
              Tus Derechos
            </Typography>
            <List>
              <ListItem>
                <ListItemText
                  primary="Acceso a Datos"
                  secondary="Solicitar acceso a tus datos personales e información de cuenta"
                />
              </ListItem>
              <ListItem>
                <ListItemText
                  primary="Portabilidad de Datos"
                  secondary="Exportar tus datos en un formato legible por máquina"
                />
              </ListItem>
              <ListItem>
                <ListItemText
                  primary="Eliminación de Datos"
                  secondary="Solicitar la eliminación de tu cuenta y datos asociados"
                />
              </ListItem>
              <ListItem>
                <ListItemText
                  primary="Corrección de Datos"
                  secondary="Actualizar o corregir tu información personal"
                />
              </ListItem>
            </List>
          </PolicySection>
        </Grid>

        <Grid item xs={12}>
          <Card sx={{ 
            bgcolor: (theme) => theme.palette.mode === 'dark' ? 'grey.800' : 'grey.50',
            border: '1px solid', 
            borderColor: (theme) => theme.palette.mode === 'dark' ? 'grey.700' : 'grey.200'
          }}>
            <CardContent>
              <Typography variant="h6" gutterBottom>
                Información de Contacto
              </Typography>
              <Typography variant="body1" paragraph>
                Si tienes preguntas sobre esta Política de Privacidad o nuestras prácticas de datos, por favor contáctanos:
              </Typography>
              <Typography variant="body2" sx={{ color: 'text.primary', fontWeight: 500 }}>
                Email: privacy@example.com<br />
                Soporte: support@example.com<br />
                Dirección: Disponible bajo solicitud
              </Typography>

              <Divider sx={{ my: 2 }} />

              <Typography variant="body2" color="text.secondary">
                Esta política puede ser actualizada periódicamente para reflejar cambios en nuestras prácticas o requisitos legales.
                Notificaremos a los usuarios de cambios significativos vía correo electrónico o a través de nuestro servicio.
              </Typography>
            </CardContent>
          </Card>
        </Grid>
      </Grid>
    </Container>
  );
}

export default Privacy;
