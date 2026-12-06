import { Component } from "react";

export default class ErrorBoundary extends Component {
  state = { error: null };

  static getDerivedStateFromError(error) {
    return { error };
  }

  render() {
    if (!this.state.error) return this.props.children;
    return (
      <main className="auth">
        <section className="auth__panel" role="alert">
          <h1>Something went wrong</h1>
          <p className="muted">The page hit an unexpected error. Reload to try again.</p>
          <p className="error">{this.state.error.message}</p>
          <button className="btn btn--primary" onClick={() => window.location.reload()}>Reload</button>
        </section>
      </main>
    );
  }
}
