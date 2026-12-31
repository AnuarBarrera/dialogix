import React, { useEffect, useState } from 'react';
import {
  Container,
  Box,
  Typography,
  Grid,
  Paper,
  List,
  ListItem,
  ListItemText,
  CircularProgress,
  Alert,
  Divider,
  Button,
} from '@mui/material';
import { BarChart, Bar, XAxis, YAxis, ResponsiveContainer } from 'recharts';
import ChatIcon from '@mui/icons-material/Chat';
import CheckCircleIcon from '@mui/icons-material/CheckCircle';
import SpeedIcon from '@mui/icons-material/Speed';
import TrendingUpIcon from '@mui/icons-material/TrendingUp';
import ReplyIcon from '@mui/icons-material/Reply';
import HelpOutlineIcon from '@mui/icons-material/HelpOutline';
import { useAuth } from '../AuthContext';
import { Link } from 'react-router-dom';
import SubscriptionInfo from '../components/SubscriptionInfo';

const StatCard = ({ title, value, icon }) => (
  <Paper
    sx={{
      p: 2,
      display: 'flex',
      flexDirection: 'column',
      alignItems: 'center',
      justifyContent: 'center',
      height: '150px',
    }}
  >
    {icon}
    <Typography component="h2" variant="h6" color="text.secondary" gutterBottom sx={{ textAlign: 'center' }}>
      {title}
    </Typography>
    <Typography component="p" variant="h4">
      {value ?? 'N/A'}
    </Typography>
  </Paper>
);

function Dashboard() {
  const { isAuthenticated, user, token } = useAuth();
  const [stats, setStats] = useState(null);
  const [chartData, setChartData] = useState([]);
  const [recentActivity, setRecentActivity] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    if (isAuthenticated && token) { // Ensure token is available
      const fetchData = async () => {
        setLoading(true);
        setError(null);
        try {
          const response = await fetch('/api/v1/tenants/subscriptions/my-subscription/', {
            headers: {
              'Authorization': `Bearer ${token}`,
              'Content-Type': 'application/json',
            },
          });

          if (!response.ok) {
            throw new Error('Network response was not ok');
          }

          const data = await response.json();
          
          // The API now returns dashboard-specific data under the `dashboard_data` key
          const dashboardData = data.dashboard_data;
          
          if (dashboardData) {
            setStats({
              totalConversations: dashboardData.total_conversations,
              resolvedCases: dashboardData.resolved_cases,
              avgResponseTime: dashboardData.avg_response_time ?? 'N/A', 
              automationRate: dashboardData.automation_rate ? `${dashboardData.automation_rate}%` : 'N/A',
              responseRate: dashboardData.response_rate ?? 'N/A',
            });

            // Assuming conversations_by_channel is an object like { "WEB": 10, "MOBILE": 5 }
            if (dashboardData.conversations_by_channel) {
              const formattedChartData = Object.entries(dashboardData.conversations_by_channel).map(([name, count]) => ({
                name,
                count,
              }));
              setChartData(formattedChartData);
            } else {
              setChartData([]);
            }
            
            // Assuming recent_activity is an array of objects
            if (dashboardData.recent_activity) {
              const formattedActivity = dashboardData.recent_activity.map(act => ({
                id: act.id, // Ensure your DTO has a unique id
                type: act.type,
                description: act.description,
                time: new Date(act.timestamp).toLocaleString(), // Format timestamp
              }));
              setRecentActivity(formattedActivity);
            } else {
              setRecentActivity([]);
            }
          } else {
            // Set to default empty state if usage data is not present
            setStats({
              totalConversations: 0,
              resolvedCases: 0,
              avgResponseTime: '0s',
              automationRate: '0%',
              responseRate: '0%',
            });
            setChartData([]);
            setRecentActivity([]);
          }

        } catch (err) {
          console.error('Error fetching dashboard data:', err);
          setError('Error al cargar los datos del panel de control.');
        } finally {
          setLoading(false);
        }
      };
      fetchData();
    } else if (!isAuthenticated) {
      setLoading(false);
      setError('Por favor inicia sesión para ver tu panel de control.');
    }
  }, [isAuthenticated, token]);

  if (loading) {
    return (
      <Container maxWidth="lg" sx={{ mt: 4, mb: 4, textAlign: 'center' }}>
        <CircularProgress />
        <Typography sx={{ mt: 2 }}>Cargando Panel de Control...</Typography>
      </Container>
    );
  }

  if (error) {
    return (
      <Container maxWidth="lg" sx={{ mt: 4, mb: 4 }}>
        <Alert severity="error">{error}</Alert>
      </Container>
    );
  }

  return (
    <Container maxWidth="lg" sx={{ mt: 4, mb: 4 }}>
      <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 2 }}>
        <Typography component="h1" variant="h4" gutterBottom>
          Bienvenido, {user?.name || 'Usuario'}!
        </Typography>
        <Button
          component={Link}
          to="/help"
          variant="outlined"
          startIcon={<HelpOutlineIcon />}
          sx={{ height: 'fit-content' }}
        >
          Ayuda
        </Button>
      </Box>
      
      <SubscriptionInfo />

      <Grid container spacing={3} sx={{ mt: 2 }}>
        {/* Stat Cards */}
        <Grid item xs={12} sm={6} md={2.4}>
          <StatCard title="Conversaciones Totales" value={stats?.totalConversations} icon={<ChatIcon sx={{ fontSize: 40, mb: 1 }} color="action" />} />
        </Grid>
        <Grid item xs={12} sm={6} md={2.4}>
          <StatCard title="Casos Resueltos" value={stats?.resolvedCases} icon={<CheckCircleIcon sx={{ fontSize: 40, mb: 1 }} color="action" />} />
        </Grid>
        <Grid item xs={12} sm={6} md={2.4}>
          <StatCard title="Tiempo de Respuesta Prom." value={stats?.avgResponseTime} icon={<SpeedIcon sx={{ fontSize: 40, mb: 1 }} color="action" />} />
        </Grid>
        <Grid item xs={12} sm={6} md={2.4}>
          <StatCard title="Tasa de Respuesta" value={stats?.responseRate} icon={<ReplyIcon sx={{ fontSize: 40, mb: 1 }} color="action" />} />
        </Grid>
        <Grid item xs={12} sm={6} md={2.4}>
          <StatCard title="Tasa de Automatización" value={stats?.automationRate} icon={<TrendingUpIcon sx={{ fontSize: 40, mb: 1 }} color="action" />} />
        </Grid>

        {/* Conversations by Channel Chart */}
        <Grid item xs={12} md={7}>
          <Paper sx={{ p: 2, display: 'flex', flexDirection: 'column', height: 300 }}>
            <Typography variant="h6" gutterBottom>
              Conversaciones por Canal
            </Typography>
            {chartData.length > 0 ? (
              <ResponsiveContainer>
                <BarChart data={chartData}>
                  <XAxis dataKey="name" />
                  <YAxis />
                  <Bar dataKey="count" fill="#1976d2" />
                </BarChart>
              </ResponsiveContainer>
            ) : (
              <Box sx={{ flexGrow: 1, display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
                <Typography color="text.secondary">No hay datos de conversaciones disponibles aún.</Typography>
              </Box>
            )}
          </Paper>
        </Grid>

        {/* Recent Activity */}
        <Grid item xs={12} md={5}>
          <Paper sx={{ p: 2, display: 'flex', flexDirection: 'column', height: 300 }}>
            <Typography variant="h6" gutterBottom>
              Actividad Reciente
            </Typography>
            <Box sx={{ flexGrow: 1, overflow: 'auto' }}>
              {recentActivity.length > 0 ? (
                <List>
                  {recentActivity.map((activity, index) => (
                    <React.Fragment key={activity.id}>
                      <ListItem>
                        <ListItemText
                          primary={activity.type}
                          secondary={activity.description}
                        />
                        <Typography variant="body2" color="text.secondary">{activity.time}</Typography>
                      </ListItem>
                      {index < recentActivity.length - 1 && <Divider />}
                    </React.Fragment>
                  ))}
                </List>
              ) : (
                <Box sx={{ height: '100%', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
                  <Typography color="text.secondary">No hay actividad reciente para mostrar.</Typography>
                </Box>
              )}
            </Box>
          </Paper>
        </Grid>
      </Grid>
    </Container>
  );
}

export default Dashboard;
