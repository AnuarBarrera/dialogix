import React from 'react';
import {
  Container,
  Typography,
  Box,
  Card,
  CardContent,
  Grid,
  List,
  ListItem,
  ListItemText,
  Divider,
  Chip,
  Alert,
} from '@mui/material';
import ApiIcon from '@mui/icons-material/Api';
import ChannelIcon from '@mui/icons-material/Forum';
import RuleIcon from '@mui/icons-material/Rule';
import InfoIcon from '@mui/icons-material/Info';

const HelpSection = ({ title, icon, children }) => (
  <Card sx={{ mb: 3, boxShadow: 2 }}>
    <CardContent>
      <Box sx={{ display: 'flex', alignItems: 'center', mb: 2 }}>
        {icon}
        <Typography variant="h5" component="h2" sx={{ ml: 2, fontWeight: 600 }}>
          {title}
        </Typography>
      </Box>
      {children}
    </CardContent>
  </Card>
);

function Help() {
  return (
    <Container maxWidth="lg" sx={{ mt: 4, mb: 4 }}>
      <Typography variant="h3" component="h1" gutterBottom sx={{ textAlign: 'center', mb: 4 }}>
        Centro de Ayuda
      </Typography>

      <Alert severity="info" sx={{ mb: 4 }}>
        <Typography variant="body1">
          Aquí encontrarás guías paso a paso para configurar y usar todas las funciones de DIALOGIX.
        </Typography>
      </Alert>

      <Grid container spacing={3}>
        <Grid item xs={12}>
          <HelpSection
            title="Cómo obtener tu API Key de Gemini"
            icon={<ApiIcon color="primary" sx={{ fontSize: 30 }} />}
          >
            <Typography variant="body1" paragraph>
              Para usar DIALOGIX necesitas una API Key de Google Gemini. Sigue estos pasos:
            </Typography>

            <List>
              <ListItem>
                <ListItemText
                  primary="1. Accede a Google AI Studio"
                  secondary="Visita https://aistudio.google.com/ e inicia sesión con tu cuenta de Google"
                />
              </ListItem>
              <ListItem>
                <ListItemText
                  primary="2. Crea un nuevo proyecto"
                  secondary="Si es tu primera vez, crea un nuevo proyecto o selecciona uno existente"
                />
              </ListItem>
              <ListItem>
                <ListItemText
                  primary="3. Obtén la API Key"
                  secondary="Ve a la sección 'API Keys' y haz clic en 'Create API Key'"
                />
              </ListItem>
              <ListItem>
                <ListItemText
                  primary="4. Configura en DIALOGIX"
                  secondary="Ve a Configuración → Configuración de IA y pega tu API Key en el campo correspondiente"
                />
              </ListItem>
            </List>

            <Alert severity="warning" sx={{ mt: 2 }}>
              <Typography variant="body2">
                <strong>Importante:</strong> Mantén tu API Key segura y nunca la compartas.
                Puedes establecer límites de uso en Google AI Studio para controlar los costos.
              </Typography>
            </Alert>
          </HelpSection>
        </Grid>

        <Grid item xs={12}>
          <HelpSection
            title="Cómo agregar un canal de comunicación"
            icon={<ChannelIcon color="secondary" sx={{ fontSize: 30 }} />}
          >
            <Typography variant="body1" paragraph>
              Los canales te permiten conectar Gmail con tu chatbot:
            </Typography>

            <List>
              <ListItem>
                <ListItemText
                  primary="1. Accede a la configuración"
                  secondary="Ve a Configuración → Configuración de Canales"
                />
              </ListItem>
              <ListItem>
                <ListItemText
                  primary="2. Selecciona agregar canal de email"
                  secondary="Elige entre los canales disponibles (solo Gmail, por ahora)"
                />
              </ListItem>
              <ListItem>
                <ListItemText
                  primary="3. Selecciona Conectar con Google"
                  secondary="Otorga los permisos para tu cuenta de Gmail"
                />
              </ListItem>
              <ListItem>
                <ListItemText
                  primary="4. Google conectado será habilitado"
                  secondary="El canal se conectará exitosamente"
                />
              </ListItem>
            </List>

            <Box sx={{ mt: 2 }}>
              <Typography variant="subtitle2" gutterBottom>Próximamente - Tipos de Canales Disponibles:</Typography>
              <Box sx={{ display: 'flex', gap: 1, flexWrap: 'wrap' }}>
                <Chip label="Web Chat" color="primary" variant="outlined" />
                <Chip label="WhatsApp" color="success" variant="outlined" />
                <Chip label="Telegram" color="info" variant="outlined" />
                <Chip label="Facebook" color="primary" variant="outlined" />
              </Box>
            </Box>
          </HelpSection>
        </Grid>

        <Grid item xs={12}>
          <HelpSection
            title="Cómo configurar reglas de escalamiento"
            icon={<RuleIcon color="warning" sx={{ fontSize: 30 }} />}
          >
            <Typography variant="body1" paragraph>
              Las reglas de escalamiento determinan cuándo y cómo transferir conversaciones a agentes humanos:
            </Typography>

            <List>
              <ListItem>
                <ListItemText
                  primary="1. Accede a las reglas"
                  secondary="Ve a Configuración → Reglas de Escalamiento"
                />
              </ListItem>
              <ListItem>
                <ListItemText
                  primary="2. Crea una nueva regla"
                  secondary="Haz clic en 'Agregar Regla' y define las condiciones de escalamiento"
                />
              </ListItem>
              <ListItem>
                <ListItemText
                  primary="3. Configura las condiciones"
                  secondary="Define el Tipo de Regla: por Dominio, usuario o email específico, razón del mensaje (por análisis de IA)."
                />
              </ListItem>
              <ListItem>
                <ListItemText
                  primary="4. Asigna la acción"
                  secondary="Marcar como leído, escalado para especificar a qué email de agente o departamento transferir la conversación, responder y escalar, solo responder (respuesta genérica)"
                />
              </ListItem>
              <ListItem>
                <ListItemText
                  primary="5. Prueba y activa"
                  secondary="Prueba la regla con conversaciones de ejemplo antes de activarla"
                />
              </ListItem>
            </List>

            <Box sx={{ mt: 2 }}>
              <Typography variant="subtitle2" gutterBottom>Tipos de escalamiento:</Typography>
              <List dense>
                <ListItem sx={{ pl: 0 }}>
                  <ListItemText
                    primary="Dominio"
                    secondary="Acción para el dominio del email"
                  />
                </ListItem>
                <ListItem sx={{ pl: 0 }}>
                  <ListItemText
                    primary="Usuario o email específico"
                    secondary="Acción para email específico"
                  />
                </ListItem>
                <ListItem sx={{ pl: 0 }}>
                  <ListItemText
                    primary="Razón del mensaje"
                    secondary="La IA analiza el cuerpo del email"
                  />
                </ListItem>
              </List>
            </Box>
          </HelpSection>
        </Grid>

        <Grid item xs={12}>
          <HelpSection
            title="Información adicional"
            icon={<InfoIcon color="info" sx={{ fontSize: 30 }} />}
          >
            <Typography variant="body1" paragraph>
              Recursos adicionales para aprovechar al máximo DIALOGIX:
            </Typography>

            <List>
              <ListItem>
                <ListItemText
                  primary="Panel de métricas"
                  secondary="Monitorea el rendimiento de tu chatbot desde la página principal"
                />
              </ListItem>
              <ListItem>
                <ListItemText
                  primary="Planes y límites"
                  secondary="Revisa tu plan actual y límites de uso en la sección de suscripción"
                />
              </ListItem>
              <ListItem>
                <ListItemText
                  primary="Historial de conversaciones"
                  secondary="Accede al historial completo para análisis y mejoras"
                />
              </ListItem>
            </List>

            <Divider sx={{ my: 2 }} />

            <Typography variant="body2" color="text.secondary">
              ¿Necesitas más ayuda? Contacta a nuestro equipo de soporte a través del chat en vivo
              o envía un email a support@example.com{}
            </Typography>
          </HelpSection>
        </Grid>
      </Grid>
    </Container>
  );
}

export default Help;
