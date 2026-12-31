import { MotionConfig } from 'motion/react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { CaseProvider } from './CaseContext';
import { AppShell } from '../components/layout/AppShell';
import { ToastProvider } from '../components/ui/Toast';
import { ChasePage } from '../pages/ChasePage';
import { CheckPage } from '../pages/CheckPage';
import { ClearPage } from '../pages/ClearPage';
import { HomePage } from '../pages/HomePage';
import { VerifyPage } from '../pages/VerifyPage';

export function App() {
  return (
    <MotionConfig reducedMotion="user">
      <ToastProvider>
        <CaseProvider>
          <BrowserRouter>
            <AppShell>
              <Routes>
                <Route path="/" element={<HomePage />} />
                <Route path="/check" element={<CheckPage />} />
                <Route path="/chase" element={<ChasePage />} />
                <Route path="/clear" element={<ClearPage />} />
                <Route path="/verify" element={<VerifyPage />} />
                <Route path="*" element={<Navigate to="/" replace />} />
              </Routes>
            </AppShell>
          </BrowserRouter>
        </CaseProvider>
      </ToastProvider>
    </MotionConfig>
  );
}

export default App;
