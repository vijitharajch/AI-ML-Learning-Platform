import { useState } from 'react';
import {
  AlertCircle,
  ArrowLeft,
  BrainCircuit,
  ChevronRight,
  Eye,
  EyeOff,
  Lock,
  Mail,
  MessageCircle,
  ShieldCheck,
  Sparkles,
  TrendingUp,
  User
} from 'lucide-react';
import { api } from '../api';
import { isValidEmail } from '../data/learningData';
import { HeroIllustration } from './SharedUI';

export default function AuthPortal({
  authView,
  setAuthView,
  authNotice,
  setAuthNotice,
  onAuthenticated,
  health
}) {
  const [loginEmail, setLoginEmail] = useState('');
  const [loginPassword, setLoginPassword] = useState('');
  const [rememberMe, setRememberMe] = useState(false);
  const [showLoginPwd, setShowLoginPwd] = useState(false);

  const [fullName, setFullName] = useState('');
  const [signupEmail, setSignupEmail] = useState('');
  const [signupPassword, setSignupPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [acceptedTerms, setAcceptedTerms] = useState(false);
  const [showSignupPwd, setShowSignupPwd] = useState(false);
  const [showConfirmPwd, setShowConfirmPwd] = useState(false);
  const [showTermsModal, setShowTermsModal] = useState(false);

  const [forgotEmail, setForgotEmail] = useState('');
  const [forgotResult, setForgotResult] = useState('');

  const [submitting, setSubmitting] = useState(false);
  const [formError, setFormError] = useState('');

  const switchView = (next) => {
    setAuthView(next);
    setFormError('');
    setForgotResult('');
    setAuthNotice('');
  };

  const handleLoginSubmit = async (e) => {
    e.preventDefault();
    setFormError('');
    if (!isValidEmail(loginEmail)) {
      return setFormError('Please enter a valid email address.');
    }
    if (!loginPassword) {
      return setFormError('Please enter your password.');
    }
    setSubmitting(true);
    try {
      const res = await api.login({
        email: loginEmail.trim(),
        password: loginPassword,
        remember_me: rememberMe
      });
      setLoginPassword('');
      onAuthenticated(res.user);
    } catch (err) {
      setFormError(err.message || 'Unable to sign in. Check your credentials.');
    } finally {
      setSubmitting(false);
    }
  };

  const handleSignupSubmit = async (e) => {
    e.preventDefault();
    setFormError('');
    if (fullName.trim().length < 2) {
      return setFormError('Please enter your full name (at least 2 characters).');
    }
    if (!isValidEmail(signupEmail)) {
      return setFormError('Please enter a valid email address.');
    }
    if (signupPassword.length < 8 || !/[A-Za-z]/.test(signupPassword) || !/\d/.test(signupPassword)) {
      return setFormError('Password must be at least 8 characters and include a letter and a number.');
    }
    if (signupPassword !== confirmPassword) {
      return setFormError('Passwords do not match.');
    }
    if (!acceptedTerms) {
      return setFormError('Please accept the terms and conditions to continue.');
    }
    setSubmitting(true);
    try {
      const res = await api.register({
        full_name: fullName.trim(),
        email: signupEmail.trim(),
        password: signupPassword,
        confirm_password: confirmPassword,
        accepted_terms: acceptedTerms
      });
      setSignupPassword('');
      setConfirmPassword('');
      onAuthenticated(res.user);
    } catch (err) {
      setFormError(err.message || 'Could not create account.');
    } finally {
      setSubmitting(false);
    }
  };

  const handleForgotSubmit = async (e) => {
    e.preventDefault();
    setFormError('');
    setForgotResult('');
    if (!isValidEmail(forgotEmail)) {
      return setFormError('Please enter a valid email address.');
    }
    setSubmitting(true);
    try {
      const res = await api.forgotPassword({ email: forgotEmail.trim() });
      setForgotResult(res.message);
    } catch (err) {
      setFormError(err.message || 'Could not submit request.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="auth-shell">
      <div className="auth-showcase">
        <div className="auth-brand">
          <div className="logo">
            <BrainCircuit size={21} strokeWidth={1.9} />
          </div>
          <div>
            <b>LearnML</b>
            <small>AI LEARNING STUDIO</small>
          </div>
        </div>

        <div className="auth-showcase-body">
          <span className="eyebrow-pill">
            <Sparkles size={13} /> PERSONALIZED ML WORKSPACE
          </span>
          <h1>
            Master Machine Learning at <em>your own pace.</em>
          </h1>
          <p>
            Interactive visualizations, an AI-guided personal tutor, a Python sandbox, and an adaptive curriculum
            tailored to every quiz you complete.
          </p>

          <div className="auth-art-frame">
            <HeroIllustration />
          </div>

          <div className="auth-highlights">
            <div className="auth-hl">
              <MessageCircle size={16} />
              <span>AI Tutor + Voice</span>
            </div>
            <div className="auth-hl">
              <TrendingUp size={16} />
              <span>Live ML Visualizer</span>
            </div>
            <div className="auth-hl">
              <ShieldCheck size={16} />
              <span>Private Progress</span>
            </div>
          </div>
        </div>

        <div className="auth-showcase-foot">
          <small className="api-pill">
            <i className={health?.status === 'ok' ? 'green' : ''} />
            {health?.status === 'ok' ? 'Backend API connected' : 'Checking backend status'}
          </small>
        </div>
      </div>

      <div className="auth-card-wrap">
        <div className="auth-card">
          <div className="auth-mobile-brand">
            <div className="logo">
              <BrainCircuit size={19} />
            </div>
            <div>
              <b>LearnML</b>
              <small>AI LEARNING STUDIO</small>
            </div>
          </div>

          {authNotice && (
            <div className="auth-banner info" role="status">
              <AlertCircle size={15} />
              <span>{authNotice}</span>
            </div>
          )}

          {formError && (
            <div className="auth-banner error" role="alert">
              <AlertCircle size={15} />
              <span>{formError}</span>
            </div>
          )}

          {authView === 'login' && (
            <>
              <div className="auth-head">
                <span className="eyebrow">SIGN IN</span>
                <h2>Welcome back</h2>
                <p>Enter your credentials to access your personal ML learning workspace.</p>
              </div>

              <form onSubmit={handleLoginSubmit} noValidate className="auth-form">
                <div className="field">
                  <label htmlFor="login-email">Email address</label>
                  <div className="input-wrap">
                    <Mail size={16} />
                    <input
                      id="login-email"
                      type="email"
                      autoComplete="email"
                      value={loginEmail}
                      onChange={(e) => setLoginEmail(e.target.value)}
                      placeholder="you@example.com"
                      required
                    />
                  </div>
                </div>

                <div className="field">
                  <label htmlFor="login-password">Password</label>
                  <div className="input-wrap">
                    <Lock size={16} />
                    <input
                      id="login-password"
                      type={showLoginPwd ? 'text' : 'password'}
                      autoComplete="current-password"
                      value={loginPassword}
                      onChange={(e) => setLoginPassword(e.target.value)}
                      placeholder="Enter your password"
                      required
                    />
                    <button
                      type="button"
                      className="eye-btn"
                      onClick={() => setShowLoginPwd((v) => !v)}
                      aria-label={showLoginPwd ? 'Hide password' : 'Show password'}
                    >
                      {showLoginPwd ? <EyeOff size={16} /> : <Eye size={16} />}
                    </button>
                  </div>
                </div>

                <div className="auth-row-between">
                  <label className="check-inline">
                    <input
                      type="checkbox"
                      checked={rememberMe}
                      onChange={(e) => setRememberMe(e.target.checked)}
                    />
                    <span>Remember me for 30 days</span>
                  </label>
                  <button
                    type="button"
                    className="mini-link"
                    onClick={() => {
                      setForgotEmail(loginEmail);
                      switchView('forgot');
                    }}
                  >
                    Forgot password?
                  </button>
                </div>

                <button type="submit" className="btn-primary auth-submit" disabled={submitting}>
                  {submitting ? 'Signing in…' : 'Log in'} <ChevronRight size={16} />
                </button>
              </form>

              <p className="auth-switch">
                New to LearnML?{' '}
                <button type="button" className="mini-link" onClick={() => switchView('signup')}>
                  Create an account
                </button>
              </p>
            </>
          )}

          {authView === 'signup' && (
            <>
              <div className="auth-head">
                <span className="eyebrow">GET STARTED</span>
                <h2>Create your account</h2>
                <p>Start tracking your Machine Learning skills, quizzes, and personalized roadmap.</p>
              </div>

              <form onSubmit={handleSignupSubmit} noValidate className="auth-form">
                <div className="field">
                  <label htmlFor="signup-name">Full name</label>
                  <div className="input-wrap">
                    <User size={16} />
                    <input
                      id="signup-name"
                      type="text"
                      autoComplete="name"
                      value={fullName}
                      onChange={(e) => setFullName(e.target.value)}
                      placeholder="Ada Lovelace"
                      required
                    />
                  </div>
                </div>

                <div className="field">
                  <label htmlFor="signup-email">Email address</label>
                  <div className="input-wrap">
                    <Mail size={16} />
                    <input
                      id="signup-email"
                      type="email"
                      autoComplete="email"
                      value={signupEmail}
                      onChange={(e) => setSignupEmail(e.target.value)}
                      placeholder="ada@example.com"
                      required
                    />
                  </div>
                </div>

                <div className="field">
                  <label htmlFor="signup-password">Password</label>
                  <div className="input-wrap">
                    <Lock size={16} />
                    <input
                      id="signup-password"
                      type={showSignupPwd ? 'text' : 'password'}
                      autoComplete="new-password"
                      value={signupPassword}
                      onChange={(e) => setSignupPassword(e.target.value)}
                      placeholder="Min 8 chars, letter + number"
                      required
                    />
                    <button
                      type="button"
                      className="eye-btn"
                      onClick={() => setShowSignupPwd((v) => !v)}
                      aria-label={showSignupPwd ? 'Hide password' : 'Show password'}
                    >
                      {showSignupPwd ? <EyeOff size={16} /> : <Eye size={16} />}
                    </button>
                  </div>
                </div>

                <div className="field">
                  <label htmlFor="signup-confirm">Confirm password</label>
                  <div className="input-wrap">
                    <Lock size={16} />
                    <input
                      id="signup-confirm"
                      type={showConfirmPwd ? 'text' : 'password'}
                      autoComplete="new-password"
                      value={confirmPassword}
                      onChange={(e) => setConfirmPassword(e.target.value)}
                      placeholder="Re-enter your password"
                      required
                    />
                    <button
                      type="button"
                      className="eye-btn"
                      onClick={() => setShowConfirmPwd((v) => !v)}
                      aria-label={showConfirmPwd ? 'Hide confirm password' : 'Show confirm password'}
                    >
                      {showConfirmPwd ? <EyeOff size={16} /> : <Eye size={16} />}
                    </button>
                  </div>
                </div>

                <label className="check-inline">
                  <input
                    type="checkbox"
                    checked={acceptedTerms}
                    onChange={(e) => setAcceptedTerms(e.target.checked)}
                  />
                  <span>
                    I agree to the{' '}
                    <button
                      type="button"
                      className="mini-link"
                      onClick={(e) => {
                        e.preventDefault();
                        setShowTermsModal((v) => !v);
                      }}
                    >
                      Terms &amp; Privacy Notice
                    </button>
                  </span>
                </label>

                {showTermsModal && (
                  <div className="callout-note" style={{ marginTop: 4 }}>
                    LearnML stores your profile, quiz history, and study preferences securely in the application
                    database to personalize your learning experience. Passwords are hashed using Argon2id and never
                    stored in plaintext.
                  </div>
                )}

                <button type="submit" className="btn-primary auth-submit" disabled={submitting}>
                  {submitting ? 'Creating account…' : 'Create Account'} <ChevronRight size={16} />
                </button>
              </form>

              <p className="auth-switch">
                Already have an account?{' '}
                <button type="button" className="mini-link" onClick={() => switchView('login')}>
                  Log in
                </button>
              </p>
            </>
          )}

          {authView === 'forgot' && (
            <>
              <div className="auth-head">
                <button type="button" className="mini-link back-link" onClick={() => switchView('login')}>
                  <ArrowLeft size={14} /> Back to login
                </button>
                <span className="eyebrow">ACCOUNT RECOVERY</span>
                <h2>Reset your password</h2>
                <p>Enter the email address associated with your LearnML account.</p>
              </div>

              <form onSubmit={handleForgotSubmit} noValidate className="auth-form">
                <div className="field">
                  <label htmlFor="forgot-email">Email address</label>
                  <div className="input-wrap">
                    <Mail size={16} />
                    <input
                      id="forgot-email"
                      type="email"
                      autoComplete="email"
                      value={forgotEmail}
                      onChange={(e) => setForgotEmail(e.target.value)}
                      placeholder="you@example.com"
                      required
                    />
                  </div>
                </div>

                <button type="submit" className="btn-primary auth-submit" disabled={submitting}>
                  {submitting ? 'Checking…' : 'Request reset guidance'}
                </button>
              </form>

              {forgotResult && (
                <div className="callout-note" style={{ marginTop: 14 }} role="status">
                  {forgotResult}
                </div>
              )}

              <p className="auth-switch">
                Remembered your password?{' '}
                <button type="button" className="mini-link" onClick={() => switchView('login')}>
                  Return to Login
                </button>
              </p>
            </>
          )}
        </div>
      </div>
    </div>
  );
}
