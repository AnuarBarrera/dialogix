import React, { useEffect, useState, useCallback } from 'react';
import {
  Container,
  Box,
  Typography,
  Tabs,
  Tab,
  CircularProgress,
  Alert,
  TextField,
  Button,
  FormControl,
  InputLabel,
  Select,
  MenuItem,
  Snackbar,
  Paper,
  List,
  ListItem,
  ListItemText,
  Divider,
  Grid,
  IconButton,
  Tooltip,
  
} from '@mui/material';
import GoogleIcon from '@mui/icons-material/Google';
import AddCircleOutlineIcon from '@mui/icons-material/AddCircleOutline';

import DeleteIcon from '@mui/icons-material/Delete';
import EditIcon from '@mui/icons-material/Edit';
import api, { getGoogleAuthUrl, createEmailChannel } from '../api';
import { useAuth } from '../AuthContext';

function TabPanel(props) {
  const { children, value, index, ...other } = props;
  return (
    <div
      role="tabpanel"
      hidden={value !== index}
      id={`simple-tabpanel-${index}`}
      aria-labelledby={`simple-tab-${index}`}
      {...other}
    >
      {value === index && <Box sx={{ p: 3 }}>{children}</Box>}
    </div>
  );
}

function a11yProps(index) {
  return {
    id: `simple-tab-${index}`,
    'aria-controls': `simple-tabpanel-${index}`,
  };
}

const initialRuleFormState = {
  priority: 10,
  active: true,
  rule_type: 'message_reason',
  conditions: [{ field: 'message_text', operator: 'contains', value: '' }],
  action_type: 'escalate_to_agent',
  forward_email: '',
};

function Settings() {
  const [tabValue, setTabValue] = useState(0);
  const { tenantId, isAuthenticated } = useAuth();

  // Data states
  const [channels, setChannels] = useState([]);
  const [routingRules, setRoutingRules] = useState([]);
  
  // Rule Form State
  const [ruleForm, setRuleForm] = useState(initialRuleFormState);
  const [editingRuleId, setEditingRuleId] = useState(null);

  const [formAiSettings, setFormAiSettings] = useState({
    api_key: '',
    provider: 'gemini',
    model: 'gemini-2.5-flash',
  });
  const [savedAiSettings, setSavedAiSettings] = useState(null);

  // General states
  const [loading, setLoading] = useState(true);
  const [formLoading, setFormLoading] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');

  const getPriorityLabel = (priorityValue) => {
    switch (priorityValue) {
      case 1:
        return 'Baja';
      case 5:
        return 'Media';
      case 10:
        return 'Alta';
      default:
        return 'Desconocida';
    }
  };

  const getActionDisplay = (actionType, forwardEmail) => {
    switch (actionType) {
      case 'mark_as_read':
        return 'Marcar como Leído';
      case 'forward':
        return `Reenviar a: ${forwardEmail}`;
      case 'respond':
        return 'Solo Responder';
      case 'respond_and_forward':
        return `Responder y Reenviar a: ${forwardEmail}`;
      default:
        return 'Acción Desconocida';
    }
  };

  const getConditionDisplay = (ruleType, conditionValue) => {
    switch (ruleType) {
      case 'domain':
        return `Si el dominio es: "${conditionValue}"`;
      case 'user':
        return `Si el usuario/email es: "${conditionValue}"`;
      case 'message_reason':
        return `Si la razón del mensaje contiene: "${conditionValue}"`;
      default:
        return 'Condición Desconocida';
    }
  };

  const fetchTenantData = useCallback(async () => {
    if (!tenantId) return;
    try {
      const response = await api.get(`tenants/tenants/${tenantId}/?_=${new Date().getTime()}`);
      const config = response.data.configuration?.ai_settings;
      if (config) {
        setSavedAiSettings(config);
        setFormAiSettings({
          api_key: config.api_key || '',
          provider: config.provider || 'gemini',
          model: config.model || 'gemini-2.5-flash',
        });
      }
    } catch (err) {
      console.error('Error fetching tenant data:', err);
      setError('Error al cargar la configuración del tenant.');
    }
  }, [tenantId]);

  const fetchChannels = useCallback(async () => {
    if (!tenantId) return;
    try {
      const response = await api.get(`/channels/?tenant_id=${tenantId}`);
      const channelsData = Array.isArray(response.data) ? response.data : response.data.results;
      setChannels(channelsData || []);
    } catch (err) {
      console.error('Error fetching channels:', err);
      setError('Error al cargar los datos del canal.');
    }
  }, [tenantId]);

  const fetchRoutingRules = useCallback(async () => {
    if (!tenantId) return;
    try {
      const response = await api.get(`/routing/escalation-rules/?tenant_id=${tenantId}`);
      setRoutingRules(Array.isArray(response.data) ? response.data : response.data.results || []);
    } catch (err) {
      console.error('Error fetching routing rules:', err);
      setError('Error al cargar las reglas de escalamiento.');
    }
  }, [tenantId]);

  useEffect(() => {
    if (isAuthenticated) {
      const fetchData = async () => {
        setLoading(true);
        setError('');
        try {
          await fetchTenantData();
          await fetchChannels();
          await fetchRoutingRules();
        } catch (err) {
          // Errors are set within each fetch function
        } finally {
          setLoading(false);
        }
      };
      fetchData();
    } else {
      setLoading(false);
    }
  }, [isAuthenticated, tenantId, fetchTenantData, fetchChannels, fetchRoutingRules]);

  const handleTabChange = (event, newValue) => {
    setTabValue(newValue);
  };

  const handleAiSettingsChange = (event) => {
    const { name, value } = event.target;
    setFormAiSettings((prev) => ({ ...prev, [name]: value }));
  };

  const handleSaveAiSettings = async (event) => {
    event.preventDefault();
    setFormLoading(true);
    setError('');
    setSuccess('');
    try {
      await api.patch(`tenants/tenants/${tenantId}/update-ai-config/`, formAiSettings);
      setSuccess('¡Configuración de IA guardada exitosamente!');
      await fetchTenantData();
    } catch (err) {
      // Error logged internally - sensitive data not exposed
      setError('Error al guardar la configuración de IA.');
    } finally {
      setFormLoading(false);
    }
  };

  const handleDeleteApiKey = async () => {
    if (window.confirm('¿Estás seguro de que quieres eliminar la API Key?')) {
      setFormLoading(true);
      setError('');
      setSuccess('');
      try {
        const payload = { ...formAiSettings, api_key: '' };
        await api.patch(`tenants/tenants/${tenantId}/update-ai-config/`, payload);
        setSuccess('¡API Key eliminada exitosamente!');
        await fetchTenantData();
      } catch (err) {
        console.error('Error deleting API key:', err.response?.data || err.message);
        setError('Error al eliminar la API Key.');
      } finally {
        setFormLoading(false);
      }
    }
  };

  const handleAddEmailChannel = async () => {
    setFormLoading(true);
    setError('');
    setSuccess('');
    try {
      await createEmailChannel(tenantId);
      setSuccess('Nuevo canal de email creado. Ahora, conéctalo con Google.');
      await fetchChannels();
    } catch (err) {
      const errorMsg = err.response?.data?.error || 'Ocurrió un error inesperado.';
      setError(`Error al crear el canal: ${errorMsg}`);
    } finally {
      setFormLoading(false);
    }
  };

  const handleDeleteChannel = async (channelId) => {
    if (window.confirm('¿Estás seguro de que quieres eliminar este canal?')) {
      setFormLoading(true);
      setError('');
      setSuccess('');
      try {
        await api.delete(`/channels/${channelId}/`);
        setSuccess('Canal eliminado exitosamente.');
        await fetchChannels();
      } catch (err) {
        const errorMsg = err.response?.data?.detail || 'Ocurrió un error inesperado.';
        setError(`Error al eliminar el canal: ${errorMsg}`);
      } finally {
        setFormLoading(false);
      }
    }
  };

  const handleConnectGoogle = async (channelId) => {
    setFormLoading(true);
    setError('');
    try {
      const authUrlResponse = await getGoogleAuthUrl(channelId);
      if (authUrlResponse.data?.url) {
        window.location.href = authUrlResponse.data.url;
      } else {
        throw new Error("No se pudo obtener la URL de autenticación de Google.");
      }
    } catch (err) {
      const errorMsg = err.response?.data?.error || 'Ocurrió un error inesperado.';
      setError(`Error al iniciar la conexión con Google: ${errorMsg}`);
      setFormLoading(false);
    }
  };

  // --- Routing Rules CRUD ---

  const handleRuleFormChange = (event) => {
    const { name, value, type, checked } = event.target;

    setRuleForm(prev => {
      let newConditions = prev.conditions;
      let newRuleType = prev.rule_type;

      if (name === 'rule_type') {
        newRuleType = value;
        // Update the field in conditions based on the new rule_type
        if (value === 'domain') {
          newConditions = [{ ...prev.conditions[0], field: 'domain', value: '' }];
        } else if (value === 'user') {
          newConditions = [{ ...prev.conditions[0], field: 'user_email', value: '' }];
        } else if (value === 'message_reason') {
          newConditions = [{ ...prev.conditions[0], field: 'message_text', value: '' }];
        }
      } else if (name === 'condition_value') {
        newConditions = [{ ...prev.conditions[0], value: value }];
      }

      return {
        ...prev,
        [name]: type === 'checkbox' ? checked : value,
        conditions: newConditions,
        rule_type: newRuleType,
      };
    });
  };

  const handleRuleSubmit = async (event) => {
    event.preventDefault();
    setFormLoading(true);
    setError('');
    setSuccess('');
    
    const payload = {
      ...ruleForm,
      priority: parseInt(ruleForm.priority, 10),
      tenant_id: tenantId,
    };

    try {
      if (editingRuleId) {
        await api.put(`/routing/escalation-rules/${editingRuleId}/`, payload);
        setSuccess('¡Regla actualizada exitosamente!');
      } else {
        await api.post('/routing/escalation-rules/', payload);
        setSuccess('¡Regla creada exitosamente!');
      }
      setRuleForm(initialRuleFormState);
      setEditingRuleId(null);
      await fetchRoutingRules();
    } catch (err) {
      const errorMsg = err.response?.data?.detail || 'Error al guardar la regla.';
      setError(errorMsg);
    } finally {
      setFormLoading(false);
    }
  };

  const handleEditRule = (rule) => {
    setEditingRuleId(rule.id);
    setRuleForm({
      priority: rule.priority,
      active: rule.active,
      rule_type: rule.rule_type,
      conditions: rule.conditions,
      action_type: rule.action_type,
      forward_email: rule.forward_email || '',
    });
  };
  
  const handleCancelEdit = () => {
    setEditingRuleId(null);
    setRuleForm(initialRuleFormState);
  };

  const handleDeleteRule = async (ruleId) => {
    if (window.confirm('¿Estás seguro de que quieres eliminar esta regla?')) {
      setFormLoading(true);
      setError('');
      setSuccess('');
      try {
        await api.delete(`/routing/escalation-rules/${ruleId}/`);
        setSuccess('Regla eliminada exitosamente.');
        await fetchRoutingRules();
      } catch (err) {
        setError('Error al eliminar la regla.');
      } finally {
        setFormLoading(false);
      }
    }
  };

  const emailChannel = Array.isArray(channels) ? channels.find(c => c.type === 'EMAIL') : null;
  const apiKeyExists = !!savedAiSettings?.api_key;

  if (loading) {
    return <Container maxWidth="md" sx={{ textAlign: 'center', mt: 8 }}><CircularProgress /></Container>;
  }

  return (
    <Container maxWidth="lg">
      <Typography component="h1" variant="h4" gutterBottom sx={{ mt: 8, textAlign: 'center' }}>
        Configuración
      </Typography>
      <Box sx={{ width: '100%', borderBottom: 1, borderColor: 'divider' }}>
        <Tabs value={tabValue} onChange={handleTabChange} aria-label="settings tabs" centered>
          <Tab label="Canales" {...a11yProps(0)} />
          {/* <Tab label="AI Models" {...a11yProps(1)} /> */}
          <Tab label="Reglas de Escalamiento" {...a11yProps(1)} />
        </Tabs>
      </Box>

      <TabPanel value={tabValue} index={0}>
        <Grid container spacing={3}>
          {/* GCP Access Disclaimer - Only show when Google is not connected */}
          {(!emailChannel || !emailChannel.is_active) && (
            <Grid item xs={12}>
              <Alert severity="info" sx={{ mb: 2 }}>
                <Typography variant="body1" sx={{ mb: 1, fontWeight: 600 }}>
                  🔒 Conexión Segura con Google
                </Typography>
                <Typography variant="body2" sx={{ mb: 1 }}>
                  Al conectar tu Gmail, Google te mostrará una pantalla de advertencia. <strong>¡Esto es completamente normal y seguro!</strong>
                </Typography>
                <Typography variant="body2" sx={{ mb: 1 }}>
                  <strong>¿Por qué aparece esta advertencia?</strong> DIALOGIX está actualmente en fase beta y en proceso de verificación por Google.
                  Esta advertencia desaparecerá una vez completemos el proceso de revisión oficial.
                </Typography>
                <Typography variant="body2" sx={{ mb: 1 }}>
                  <strong>Tu seguridad es nuestra prioridad:</strong> Solo solicitamos los permisos mínimos necesarios para leer y responder tus correos.
                  Nunca compartimos tu información con terceros y puedes revocar el acceso en cualquier momento desde tu cuenta de Google.
                </Typography>
                <Typography variant="body2" sx={{ fontStyle: 'italic' }}>
                  Para continuar, simplemente haz clic en "Avanzado" y luego en "Ir a DIALOGIX (no seguro)" en la pantalla de Google.
                </Typography>
              </Alert>
            </Grid>
          )}
          <Grid item xs={12}>
            <Paper sx={{ p: 3 }}>
              <Typography variant="h6" gutterBottom>Canal de Email</Typography>
              {emailChannel ? (
                <Box>
                  {emailChannel.is_active ? (
                    <Box>
                      <Typography variant="body1" sx={{ mb: 2 }}>
                        <span style={{ color: 'green' }}><GoogleIcon sx={{ verticalAlign: 'middle', mr: 1 }} />Google Conectado</span>
                      </Typography>
                      <Button
                        variant="outlined"
                        color="error"
                        startIcon={<DeleteIcon />}
                        onClick={() => handleDeleteChannel(emailChannel.id)}
                        disabled={formLoading}
                      >
                        Eliminar Canal
                      </Button>
                    </Box>
                  ) : (
                    <Box>
                      <Typography variant="body1" sx={{ mb: 2 }}>
                        <span style={{ color: 'orange' }}>Configuración Pendiente</span>
                      </Typography>
                      <Button
                        variant="contained"
                        startIcon={<GoogleIcon />}
                        onClick={() => handleConnectGoogle(emailChannel.id)}
                        disabled={formLoading}
                        sx={{ mr: 2 }}
                      >
                        Conectar con Google
                      </Button>
                      <Button
                        variant="outlined"
                        color="error"
                        startIcon={<DeleteIcon />}
                        onClick={() => handleDeleteChannel(emailChannel.id)}
                        disabled={formLoading}
                      >
                        Eliminar Canal
                      </Button>
                    </Box>
                  )}
                </Box>
              ) : (
                <Box>
                  <Typography variant="body1" sx={{ mb: 2 }}>
                    No hay canal de email configurado aún.
                  </Typography>
                  <Button
                    variant="contained"
                    startIcon={<AddCircleOutlineIcon />}
                    onClick={handleAddEmailChannel}
                    disabled={formLoading}
                  >
                    Agregar Canal de Email
                  </Button>
                </Box>
              )}
              {formLoading && <CircularProgress size={24} sx={{ ml: 2 }} />}
            </Paper>
          </Grid>
        </Grid>
      </TabPanel>

      {/* AI Models Tab - Commented out for now */}
      {/* <TabPanel value={tabValue} index={1}>
        <Grid container spacing={3}>
          <Grid item xs={12} md={6}>
            <Paper sx={{ p: 3 }}>
              <Typography variant="h6" gutterBottom>AI Model Configuration</Typography>
              {apiKeyExists ? (
                <Box sx={{ mt: 2 }}>
                  <Button variant="contained" disabled sx={{ mr: 2 }}>
                    API Key Configured
                  </Button>
                  <Button variant="outlined" color="error" onClick={handleDeleteApiKey} disabled={formLoading}>
                    Delete API Key
                  </Button>
                </Box>
              ) : (
                <Box component="form" onSubmit={handleSaveAiSettings}>
                  <TextField
                    label="API Key"
                    name="api_key"
                    type="password"
                    value={formAiSettings.api_key}
                    onChange={handleAiSettingsChange}
                    fullWidth
                    required
                    margin="normal"
                    helperText="Enter your API key"
                  />
                  <FormControl fullWidth margin="normal">
                    <InputLabel>Provider</InputLabel>
                    <Select
                      name="provider"
                      value={formAiSettings.provider}
                      onChange={handleAiSettingsChange}
                      label="Provider"
                    >
                      <MenuItem value="gemini">Gemini</MenuItem>
                    </Select>
                  </FormControl>
                  <TextField
                    label="Model"
                    name="model"
                    value={formAiSettings.model}
                    onChange={handleAiSettingsChange}
                    fullWidth
                    required
                    margin="normal"
                  />
                  <Box sx={{ mt: 2 }}>
                    <Button type="submit" variant="contained" disabled={formLoading} sx={{ mr: 2 }}>
                      {formLoading ? <CircularProgress size={24} /> : 'Save Settings'}
                    </Button>
                  </Box>
                </Box>
              )}
            </Paper>
          </Grid>
          <Grid item xs={12} md={6}>
            <Paper sx={{ p: 3 }}>
              <Typography variant="h6" gutterBottom>Current Configuration</Typography>
              <Typography variant="body1">
                <strong>Provider:</strong> {savedAiSettings?.provider || 'Not set'}
              </Typography>
              <Typography variant="body1">
                <strong>Model:</strong> {savedAiSettings?.model || 'Not set'}
              </Typography>
              <Typography variant="body1">
                <strong>API Key:</strong> {apiKeyExists ? '••••••••' : 'Not set'}
              </Typography>
            </Paper>
          </Grid>
        </Grid>
      </TabPanel> */}

      <TabPanel value={tabValue} index={1}>
        <Grid container spacing={4}>
          <Grid item xs={12} md={5}>
            <Paper sx={{ p: 3 }}>
              <Typography variant="h6" gutterBottom>{editingRuleId ? 'Editar Regla de Escalamiento' : 'Agregar Nueva Regla de Escalamiento'}</Typography>
              <Box component="form" onSubmit={handleRuleSubmit}>
                <FormControl fullWidth margin="normal">
                  <InputLabel>Prioridad</InputLabel>
                  <Select
                    name="priority"
                    value={ruleForm.priority}
                    onChange={handleRuleFormChange}
                    label="Prioridad"
                  >
                    <MenuItem value={1}>Baja</MenuItem>
                    <MenuItem value={5}>Media</MenuItem>
                    <MenuItem value={10}>Alta</MenuItem>
                  </Select>
                </FormControl>
                <FormControl fullWidth margin="normal">
                  <InputLabel>Tipo de Regla</InputLabel>
                  <Select
                    name="rule_type"
                    value={ruleForm.rule_type}
                    onChange={handleRuleFormChange}
                    label="Tipo de Regla"
                  >
                    <MenuItem value="domain">Dominio</MenuItem>
                    <MenuItem value="user">Usuario o Email Específico</MenuItem>
                    <MenuItem value="message_reason">Razón del Mensaje</MenuItem>
                  </Select>
                </FormControl>
                {ruleForm.rule_type === 'domain' && (
                  <TextField label="Valor del Dominio" name="condition_value" value={ruleForm.conditions[0].value} onChange={handleRuleFormChange} fullWidth required margin="normal" helperText="ej., 'example.com'" />
                )}
                {ruleForm.rule_type === 'user' && (
                  <TextField label="Valor del Usuario/Email" name="condition_value" value={ruleForm.conditions[0].value} onChange={handleRuleFormChange} fullWidth required margin="normal" helperText="ej., 'usuario@example.com'" />
                )}
                {ruleForm.rule_type === 'message_reason' && (
                  <TextField label="Valor de la Razón del Mensaje" name="condition_value" value={ruleForm.conditions[0].value} onChange={handleRuleFormChange} fullWidth required margin="normal" helperText="ej., 'urgente', 'soporte', etc." />
                )}
                <FormControl fullWidth margin="normal">
                  <InputLabel>Tipo de Acción</InputLabel>
                  <Select name="action_type" value={ruleForm.action_type} onChange={handleRuleFormChange} label="Tipo de Acción">
                    <MenuItem value="mark_as_read">Marcar como Leído</MenuItem>
                    <MenuItem value="forward">Reenviar a otro email (Escalar)</MenuItem>
                    <MenuItem value="respond">Solo Responder</MenuItem>
                    <MenuItem value="respond_and_forward">Responder y Reenviar</MenuItem>
                  </Select>
                </FormControl>
                {(ruleForm.action_type === 'forward' || ruleForm.action_type === 'respond_and_forward') && (
                  <TextField label="Email de Reenvío" name="forward_email" type="email" value={ruleForm.forward_email} onChange={handleRuleFormChange} fullWidth required margin="normal" />
                )}

                <Box sx={{ mt: 2, display: 'flex', gap: 2 }}>
                  <Button type="submit" variant="contained" disabled={formLoading}>
                    {formLoading ? <CircularProgress size={24} /> : (editingRuleId ? 'Actualizar Regla' : 'Guardar Regla')}
                  </Button>
                  {editingRuleId && <Button variant="outlined" onClick={handleCancelEdit}>Cancelar</Button>}
                </Box>
              </Box>
            </Paper>
          </Grid>
          <Grid item xs={12} md={7}>
            <Paper sx={{ p: 3 }}>
              <Typography variant="h6" gutterBottom>Reglas Configuradas</Typography>
              <List>
                {routingRules.length > 0 ? (
                  routingRules.map((rule) => (
                    <React.Fragment key={rule.id}>
                      <ListItem
                        secondaryAction={
                          <>
                            <Tooltip title="Editar">
                              <IconButton edge="end" aria-label="edit" onClick={() => handleEditRule(rule)}>
                                <EditIcon />
                              </IconButton>
                            </Tooltip>
                            <Tooltip title="Eliminar">
                              <IconButton edge="end" aria-label="delete" onClick={() => handleDeleteRule(rule.id)} sx={{ ml: 1 }}>
                                <DeleteIcon />
                              </IconButton>
                            </Tooltip>
                          </>
                        }
                      >
                        <ListItemText
                          primary={`Prioridad: ${getPriorityLabel(rule.priority)}`}
                          secondary={`${getConditionDisplay(rule.rule_type, rule.conditions[0]?.value)} - Acción: ${getActionDisplay(rule.action_type, rule.forward_email)}`}
                        />
                      </ListItem>
                      <Divider />
                    </React.Fragment>
                  ))
                ) : (
                  <Typography color="text.secondary">No hay reglas de escalamiento configuradas aún.</Typography>
                )}
              </List>
            </Paper>
          </Grid>
        </Grid>
      </TabPanel>

      <Snackbar open={!!success} autoHideDuration={4000} onClose={() => setSuccess('')}>
        <Alert onClose={() => setSuccess('')} severity="success" sx={{ width: '100%' }}>{success}</Alert>
      </Snackbar>
      <Snackbar open={!!error} autoHideDuration={6000} onClose={() => setError('')}>
        <Alert onClose={() => setError('')} severity="error" sx={{ width: '100%' }}>{error}</Alert>
      </Snackbar>
    </Container>
  );
}

export default Settings;