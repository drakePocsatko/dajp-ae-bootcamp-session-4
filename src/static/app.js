document.addEventListener("DOMContentLoaded", () => {
  const capabilitiesList = document.getElementById("capabilities-list");
  const capabilitySelect = document.getElementById("capability");
  const registerForm = document.getElementById("register-form");
  const registerHelper = document.getElementById("register-helper");
  const messageDiv = document.getElementById("message");
  const authStatus = document.getElementById("auth-status");
  const authButton = document.getElementById("auth-button");
  const logoutButton = document.getElementById("logout-button");
  const loginModal = document.getElementById("login-modal");
  const loginForm = document.getElementById("login-form");
  const cancelLogin = document.getElementById("cancel-login");

  let sessionToken = localStorage.getItem("sessionToken") || "";
  let currentUser = {
    username: "anonymous",
    role: "anonymous",
    email: null,
    practice_areas: [],
  };

  function getAuthHeaders() {
    const headers = {};
    if (sessionToken) {
      headers["X-Session-Token"] = sessionToken;
    }
    return headers;
  }

  function canManageCapability(practiceArea) {
    if (currentUser.role !== "practice_lead") {
      return false;
    }
    if (!currentUser.practice_areas || currentUser.practice_areas.length === 0) {
      return true;
    }
    return currentUser.practice_areas.includes(practiceArea);
  }

  async function fetchAuthMe() {
    if (!sessionToken) {
      currentUser = {
        username: "anonymous",
        role: "anonymous",
        email: null,
        practice_areas: [],
      };
      return;
    }

    try {
      const response = await fetch("/auth/me", {
        headers: getAuthHeaders(),
      });
      if (!response.ok) {
        throw new Error("Session expired");
      }
      currentUser = await response.json();
    } catch (error) {
      sessionToken = "";
      localStorage.removeItem("sessionToken");
      currentUser = {
        username: "anonymous",
        role: "anonymous",
        email: null,
        practice_areas: [],
      };
      console.error("Auth session refresh failed:", error);
    }
  }

  function updateAuthUi() {
    const emailInput = document.getElementById("email");
    const submitButton = registerForm.querySelector('button[type="submit"]');

    if (currentUser.role === "anonymous") {
      authStatus.textContent = "Not signed in";
      authButton.classList.remove("hidden");
      logoutButton.classList.add("hidden");
      registerHelper.textContent =
        "Sign in to register for capabilities. Only practice leads can unregister consultants.";
      registerHelper.className = "info";
      registerForm.classList.add("disabled");
      submitButton.disabled = true;
      emailInput.readOnly = false;
      emailInput.value = "";
      registerHelper.classList.remove("hidden");
      return;
    }

    authStatus.textContent = `Signed in as ${currentUser.username} (${currentUser.role})`;
    authButton.classList.add("hidden");
    logoutButton.classList.remove("hidden");
    registerForm.classList.remove("disabled");
    submitButton.disabled = false;

    if (currentUser.role === "consultant") {
      registerHelper.textContent = "Consultants can only register their own email.";
      registerHelper.className = "info";
      emailInput.value = currentUser.email || "";
      emailInput.readOnly = true;
      registerHelper.classList.remove("hidden");
    } else {
      registerHelper.textContent =
        "Practice leads can register and unregister consultants in their allowed practice areas.";
      registerHelper.className = "info";
      emailInput.readOnly = false;
      registerHelper.classList.remove("hidden");
    }
  }

  function showMessage(text, type = "info") {
    messageDiv.textContent = text;
    messageDiv.className = type;
    messageDiv.classList.remove("hidden");

    setTimeout(() => {
      messageDiv.classList.add("hidden");
    }, 5000);
  }

  // Function to fetch capabilities from API
  async function fetchCapabilities() {
    try {
      const response = await fetch("/capabilities");
      const capabilities = await response.json();

      // Clear loading message
      capabilitiesList.innerHTML = "";
      capabilitySelect.innerHTML = '<option value="">-- Select a capability --</option>';

      // Populate capabilities list
      Object.entries(capabilities).forEach(([name, details]) => {
        const capabilityCard = document.createElement("div");
        capabilityCard.className = "capability-card";

        const availableCapacity = details.capacity || 0;
        const currentConsultants = details.consultants ? details.consultants.length : 0;
        const canManage = canManageCapability(details.practice_area);

        // Create consultants HTML with delete icons
        const consultantsHTML =
          details.consultants && details.consultants.length > 0
            ? `<div class="consultants-section">
              <h5>Registered Consultants:</h5>
              <ul class="consultants-list">
                ${details.consultants
                  .map(
                    (email) =>
                      `<li><span class="consultant-email">${email}</span>${
                        canManage
                          ? `<button class="delete-btn" data-capability="${name}" data-email="${email}">❌</button>`
                          : ""
                      }</li>`
                  )
                  .join("")}
              </ul>
            </div>`
            : `<p><em>No consultants registered yet</em></p>`;

        capabilityCard.innerHTML = `
          <h4>${name}</h4>
          <p>${details.description}</p>
          <p><strong>Practice Area:</strong> ${details.practice_area}</p>
          <p><strong>Industry Verticals:</strong> ${details.industry_verticals ? details.industry_verticals.join(', ') : 'Not specified'}</p>
          <p><strong>Capacity:</strong> ${availableCapacity} hours/week available</p>
          <p><strong>Current Team:</strong> ${currentConsultants} consultants</p>
          <div class="consultants-container">
            ${consultantsHTML}
          </div>
        `;

        capabilitiesList.appendChild(capabilityCard);

        // Add option to select dropdown
        const option = document.createElement("option");
        option.value = name;
        option.textContent = name;
        capabilitySelect.appendChild(option);
      });

      // Add event listeners to delete buttons
      document.querySelectorAll(".delete-btn").forEach((button) => {
        button.addEventListener("click", handleUnregister);
      });
    } catch (error) {
      capabilitiesList.innerHTML =
        "<p>Failed to load capabilities. Please try again later.</p>";
      console.error("Error fetching capabilities:", error);
    }
  }

  // Handle unregister functionality
  async function handleUnregister(event) {
    const button = event.target;
    const capability = button.getAttribute("data-capability");
    const email = button.getAttribute("data-email");

    try {
      const response = await fetch(
        `/capabilities/${encodeURIComponent(
          capability
        )}/unregister?email=${encodeURIComponent(email)}`,
        {
          method: "DELETE",
          headers: getAuthHeaders(),
        }
      );

      const result = await response.json();

      if (response.ok) {
        showMessage(result.message, "success");

        // Refresh capabilities list to show updated consultants
        fetchCapabilities();
      } else {
        showMessage(result.detail || "An error occurred", "error");
      }
    } catch (error) {
      showMessage("Failed to unregister. Please try again.", "error");
      console.error("Error unregistering:", error);
    }
  }

  // Handle form submission
  registerForm.addEventListener("submit", async (event) => {
    event.preventDefault();

    const email = document.getElementById("email").value;
    const capability = document.getElementById("capability").value;

    try {
      const response = await fetch(
        `/capabilities/${encodeURIComponent(
          capability
        )}/register?email=${encodeURIComponent(email)}`,
        {
          method: "POST",
          headers: getAuthHeaders(),
        }
      );

      const result = await response.json();

      if (response.ok) {
        showMessage(result.message, "success");
        registerForm.reset();
        if (currentUser.role === "consultant") {
          document.getElementById("email").value = currentUser.email || "";
        }

        // Refresh capabilities list to show updated consultants
        fetchCapabilities();
      } else {
        showMessage(result.detail || "An error occurred", "error");
      }
    } catch (error) {
      showMessage("Failed to register. Please try again.", "error");
      console.error("Error registering:", error);
    }
  });

  authButton.addEventListener("click", () => {
    loginModal.classList.remove("hidden");
    loginModal.setAttribute("aria-hidden", "false");
  });

  cancelLogin.addEventListener("click", () => {
    loginModal.classList.add("hidden");
    loginModal.setAttribute("aria-hidden", "true");
    loginForm.reset();
  });

  logoutButton.addEventListener("click", async () => {
    try {
      await fetch("/auth/logout", {
        method: "POST",
        headers: getAuthHeaders(),
      });
    } catch (error) {
      console.error("Logout call failed:", error);
    }

    sessionToken = "";
    localStorage.removeItem("sessionToken");
    await fetchAuthMe();
    updateAuthUi();
    fetchCapabilities();
    showMessage("Signed out.", "info");
  });

  loginForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    const username = document.getElementById("username").value;
    const password = document.getElementById("password").value;

    try {
      const response = await fetch("/auth/login", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({ username, password }),
      });

      const result = await response.json();
      if (!response.ok) {
        showMessage(result.detail || "Login failed", "error");
        return;
      }

      sessionToken = result.token;
      localStorage.setItem("sessionToken", sessionToken);
      currentUser = result.user;
      updateAuthUi();
      loginModal.classList.add("hidden");
      loginModal.setAttribute("aria-hidden", "true");
      loginForm.reset();
      fetchCapabilities();
      showMessage(`Signed in as ${result.user.username}.`, "success");
    } catch (error) {
      showMessage("Login failed due to a network error.", "error");
      console.error("Error logging in:", error);
    }
  });

  // Initialize app
  async function init() {
    await fetchAuthMe();
    updateAuthUi();
    fetchCapabilities();
  }

  init();
});
