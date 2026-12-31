/*
 * Copyright 2025 Anuar Barrera
 *
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 *     http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 */

import ReactGA from 'react-ga4';

const TRACKING_ID = process.env.REACT_APP_GA_ID;

/**
 * Initialize Google Analytics
 */
export const initGA = () => {
  if (!TRACKING_ID) return;
  ReactGA.initialize(TRACKING_ID, {
    gaOptions: {
      siteSpeedSampleRate: 100, // Track all page load times
    },
  });
};

/**
 * Track page views
 * @param {string} path - The page path
 */
export const logPageView = (path) => {
  ReactGA.send({ hitType: 'pageview', page: path });
};

/**
 * Track custom events
 * @param {string} category - Event category
 * @param {string} action - Event action
 * @param {string} label - Event label (optional)
 * @param {number} value - Event value (optional)
 */
export const logEvent = (category, action, label = '', value = 0) => {
  ReactGA.event({
    category,
    action,
    label,
    value,
  });
};

/**
 * Track user registration
 */
export const logRegistration = () => {
  logEvent('User', 'Registration', 'User signed up');
};

/**
 * Track user login
 */
export const logLogin = () => {
  logEvent('User', 'Login', 'User logged in');
};

/**
 * Track user logout
 */
export const logLogout = () => {
  logEvent('User', 'Logout', 'User logged out');
};

/**
 * Track channel connection (Gmail, WhatsApp, etc.)
 * @param {string} channelType - Type of channel connected
 */
export const logChannelConnection = (channelType) => {
  logEvent('Channel', 'Connect', channelType);
};

/**
 * Track channel disconnection
 * @param {string} channelType - Type of channel disconnected
 */
export const logChannelDisconnection = (channelType) => {
  logEvent('Channel', 'Disconnect', channelType);
};

/**
 * Track settings changes
 * @param {string} setting - Setting that was changed
 */
export const logSettingChange = (setting) => {
  logEvent('Settings', 'Change', setting);
};

/**
 * Track subscription actions
 * @param {string} action - Action taken (upgrade, downgrade, cancel)
 * @param {string} plan - Plan name
 */
export const logSubscriptionAction = (action, plan) => {
  logEvent('Subscription', action, plan);
};

/**
 * Track errors
 * @param {string} description - Error description
 * @param {boolean} fatal - Whether the error is fatal
 */
export const logError = (description, fatal = false) => {
  ReactGA.event({
    category: 'Error',
    action: description,
    label: fatal ? 'Fatal' : 'Non-fatal',
  });
};

/**
 * Track timing events (for performance monitoring)
 * @param {string} category - Timing category
 * @param {string} variable - Timing variable
 * @param {number} value - Time in milliseconds
 * @param {string} label - Optional label
 */
export const logTiming = (category, variable, value, label = '') => {
  ReactGA.event({
    category: 'Timing',
    action: variable,
    label: `${category} - ${label}`,
    value: Math.round(value),
  });
};
