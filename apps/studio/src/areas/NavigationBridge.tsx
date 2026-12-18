/** Hands the router's navigation to `navigateTo`, for code that is not a component. */
import { useEffect } from 'react';
import { useNavigate } from 'react-router';

import { registerNavigate } from './navigation';

export function NavigationBridge() {
  const navigate = useNavigate();
  useEffect(() => registerNavigate((to) => void navigate(to)), [navigate]);
  return null;
}
