import React, { useState, useEffect } from 'react';
import api from '../api';
import { useAuth } from '../AuthContext';
import { Card, CardContent, Typography, Box, LinearProgress, Paper, Grid } from '@mui/material';

const SubscriptionInfo = () => {
    const [subscription, setSubscription] = useState(null);
    const [plans, setPlans] = useState([]);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState('');
    const { user } = useAuth();

    useEffect(() => {
        const fetchSubscriptionData = async () => {
            try {
                setLoading(true);
                const subResponse = await api.get('tenants/subscriptions/my-subscription/');
                setSubscription(subResponse.data);

                const plansResponse = await api.get('tenants/plans/');
                setPlans(plansResponse.data.results || plansResponse.data); // Adjust based on pagination

            } catch (err) {
                setError(err.message || 'Error al cargar los detalles de la suscripción.');
                console.error(err);
            } finally {
                setLoading(false);
            }
        };

        if (user) {
            fetchSubscriptionData();
        }
    }, [user]);

    if (loading) {
        return <p>Cargando información de suscripción...</p>;
    }

    if (error) {
        return <p style={{ color: 'red' }}>{error}</p>;
    }

    if (!subscription) {
        return <p>No se encontró información de suscripción.</p>;
    }

    const { plan, usage } = subscription;
    const monthlyUsagePercentage = plan.max_monthly_interactions > 0
        ? (usage.total_monthly / plan.max_monthly_interactions) * 100
        : 0;

    const otherPlans = plans.filter(p => p.id !== plan.id);

    return (
        <Paper elevation={3} sx={{ p: 3, mt: 4 }}>
            <Typography variant="h5" gutterBottom>
                Plan y Uso
            </Typography>
            <Grid container spacing={3}>
                <Grid item xs={12} md={6}>
                    <Card>
                        <CardContent>
                            <Typography variant="h6">Plan Actual: {plan.name}</Typography>
                            <Typography variant="body1" color="text.secondary">
                                {plan.max_monthly_interactions.toLocaleString()} interacciones mensuales
                            </Typography>
                            <Box sx={{ mt: 2 }}>
                                <Typography variant="body2">
                                    Uso Mensual: {usage.total_monthly.toLocaleString()} / {plan.max_monthly_interactions.toLocaleString()}
                                </Typography>
                                <LinearProgress
                                    variant="determinate"
                                    value={monthlyUsagePercentage}
                                    sx={{ height: 10, borderRadius: 5, mt: 1 }}
                                />
                            </Box>
                        </CardContent>
                    </Card>
                </Grid>
                {plan.name.toLowerCase() !== 'premium' && (
                    <Grid item xs={12} md={6}>
                        <Box sx={{ p: 2, border: '1px dashed grey', borderRadius: 2, height: '100%' }}>
                            <Typography variant="h6">Mejora tu Plan</Typography>
                            {otherPlans.length > 0 ? (
                                otherPlans.map(p => (
                                    <Typography key={p.id} variant="body1" sx={{ mt: 1 }}>
                                        <strong>{p.name}:</strong> {p.max_monthly_interactions.toLocaleString()} interacciones/mes.
                                    </Typography>
                                ))
                            ) : (
                                <Typography variant="body1" sx={{ mt: 1 }}>
                                    Estás en el plan más alto disponible.
                                </Typography>
                            )}
                            <Typography variant="body2" color="text.secondary" sx={{ mt: 2 }}>
                                Para mejorar tu plan, por favor contacta a nuestro equipo de soporte.
                            </Typography>
                        </Box>
                    </Grid>
                )}
            </Grid>
        </Paper>
    );
};

export default SubscriptionInfo;
