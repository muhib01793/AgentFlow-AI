import { describe, it, expect } from "vitest";
import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import LandingPage from "@/pages/LandingPage";
import { LoginPage, RegisterPage } from "@/pages/AuthPages";

function renderWithProviders(ui: React.ReactElement) {
  const qc = new QueryClient();
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter>{ui}</MemoryRouter>
    </QueryClientProvider>
  );
}

describe("AgentFlow AI Frontend", () => {
  it("renders the Landing Page with key sections", () => {
    renderWithProviders(<LandingPage />);
    expect(screen.getAllByText(/AgentFlow AI/i).length).toBeGreaterThan(0);
    expect(screen.getByText(/Enterprise Agentic Capabilities/i)).toBeInTheDocument();
    expect(screen.getByText(/Simple, Transparent Plans/i)).toBeInTheDocument();
  });

  it("renders Login Page form", () => {
    renderWithProviders(<LoginPage />);
    expect(screen.getByText(/Sign in to AgentFlow AI/i)).toBeInTheDocument();
    expect(screen.getByPlaceholderText(/you@company.com/i)).toBeInTheDocument();
  });

  it("renders Register Page form", () => {
    renderWithProviders(<RegisterPage />);
    expect(screen.getByText(/Create your AgentFlow AI account/i)).toBeInTheDocument();
    expect(screen.getByPlaceholderText(/Alex Rivera/i)).toBeInTheDocument();
  });
});
