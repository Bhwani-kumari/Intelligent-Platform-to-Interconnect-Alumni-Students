let redirectUrl = null;
let formMode = 'create'; // Track if we are creating or updating

// Persistent Login Check: Redirect if already logged in
document.addEventListener("DOMContentLoaded", function() {
    const isLoggedIn = localStorage.getItem('isLoggedIn');
    if (isLoggedIn === 'true' && window.location.pathname === "/") {
        window.location.href = "/dashboard";
    }
});

function login() {
  var email = document.getElementById("email").value.trim().toLowerCase();
  var password = document.getElementById("password").value;

  if (email === "" || password === "") {
    alert("Please enter both email and password.");
    return;
  }

  console.log("Attempting login for email:", email);
  fetch("/login", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ email: email, password: password }),
  })
    .then((response) => response.json())
    .then((data) => {
      console.log("Login response data:", data);
      if (data.success) {
        localStorage.setItem('isLoggedIn', 'true');
        localStorage.setItem('userEmail', email); // Save email for chat features
        console.log("Login successful. isLoggedIn set to:", localStorage.getItem('isLoggedIn'));
        // Show success message
        alert("Login successful!");
        // Redirect
        if (redirectUrl) {
          const urlToRedirect = redirectUrl;
          redirectUrl = null; // Reset redirectUrl
          if (urlToRedirect === 'document') {
            document.getElementById("document-modal").style.display = "block";
          } else {
            window.location.href = urlToRedirect;
          }
        } else {
          window.location.href = "/dashboard"; // Default redirect to dashboard
        }
      } else {
        alert("Login failed: " + (data.message || "Invalid credentials"));
        console.log("Login failed:", data.message);
      }
    })
    .catch((error) => {
      console.error("Error during login fetch:", error);
      alert("Server connection error. Please check if server is running.");
    });
}

function togglePassword() {
  var passwordField = document.getElementById("password");
  var icon = document.getElementById("togglePassword");

  if (passwordField.type === "password") {
    passwordField.type = "text";
    icon.classList.remove("fa-eye");
    icon.classList.add("fa-eye-slash");
  } else {
    passwordField.type = "password";
    icon.classList.remove("fa-eye-slash");
    icon.classList.add("fa-eye");
  }
}

// Dashboard link handler
document.addEventListener("DOMContentLoaded", function() {
  const dashboardLink = document.getElementById("dashboard-link");
  if (dashboardLink) {
    dashboardLink.addEventListener("click", function(e) {
      e.preventDefault();
      console.log("Dashboard link clicked. isLoggedIn:", localStorage.getItem('isLoggedIn'));
      const isLoggedIn = localStorage.getItem('isLoggedIn');
      if (isLoggedIn === 'true') {
        window.location.href = "/dashboard";
      } else {
        // Show login form and scroll to it
        redirectUrl = "/dashboard";
        alert("Please log in first to access the Dashboard.");
        // Scroll to login form
        document.querySelector('.login-card')?.scrollIntoView({ behavior: 'smooth', block: 'center' });
        // Highlight login form
        const loginCard = document.querySelector('.login-card');
        if (loginCard) {
          loginCard.style.border = "3px solid #007bff";
          loginCard.style.boxShadow = "0 0 20px rgba(0, 123, 255, 0.5)";
          setTimeout(() => {
            loginCard.style.border = "";
            loginCard.style.boxShadow = "";
          }, 3000);
        }
      }
    });
  }
});

// Document link handler
document.addEventListener("DOMContentLoaded", function() {
  const documentLink = document.getElementById("document-link");
  if (documentLink) {
    documentLink.addEventListener("click", function(e) {
      e.preventDefault();
      console.log("Document link clicked. isLoggedIn:", localStorage.getItem('isLoggedIn'));
      formMode = 'create'; // Default to create mode when clicking Log File
      // Open document modal directly without login check
      document.getElementById("document-modal").style.display = "block";
    });
  }

  // Logout link handler
  const logoutLink = document.getElementById("logout-link");
  if (logoutLink) {
    logoutLink.addEventListener("click", function(e) {
      e.preventDefault();
      document.getElementById("logout-modal").style.display = "block";
    });
  }

  // Log file form handler
  const logFileForm = document.getElementById("log-file-form");
  if (logFileForm) {
    logFileForm.addEventListener("submit", function (e) {
      e.preventDefault();
      console.log("🚀 Log file form submit triggered!");
      
      const formData = new FormData(logFileForm);
      const data = Object.fromEntries(formData.entries());
      data.mode = formMode; // Send the mode (create/update) to backend
      
      // Ensure email is present
      if (!data.email && !data.Email) {
          const userEmail = prompt("Please enter your email address to link this document:");
          if (!userEmail) {
              alert("Email is required to save your document.");
              return;
          }
          data.email = userEmail;
      }
      
      console.log("📤 Sending account data:", data);

      // Send data to create account (or update if exists)
      fetch('/create-account', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(data)
      })
      .then(response => response.json())
      .then(result => {
          // Close the modal
          document.getElementById("document-modal").style.display = "none";

          if (result.success) {
              // If user is already logged in, go to dashboard
              if (localStorage.getItem('isLoggedIn') === 'true') {
                  window.location.href = "/dashboard";
              } else {
                  alert("Document submitted and Account Created! Please login now.");
                  
                  // Auto-fill the login email field
                  const loginEmailInput = document.getElementById("email");
                  if (loginEmailInput && data.email) {
                      loginEmailInput.value = data.email;
                  }

                  const loginCard = document.querySelector('.login-card');
                  if (loginCard) {
                      loginCard.scrollIntoView({ behavior: 'smooth', block: 'center' });
                  }
              }
          } else {
              alert("Error submitting document: " + result.message);
          }
      })
      .catch(error => {
          console.error("Error:", error);
          alert("Server connection error.");
      });
    });
  } else {
      console.warn("⚠️ Warning: 'log-file-form' not found in the DOM. Document submission will not work.");
  }
});

function closeDocumentModal() {
  document.getElementById("document-modal").style.display = "none";
}

function closeLogoutModal() {
  document.getElementById("logout-modal").style.display = "none";
}

function logout() {
  localStorage.removeItem('isLoggedIn'); // Clear login flag
  localStorage.removeItem('userEmail'); // Clear user email
  console.log("Logged out. isLoggedIn removed from localStorage");
  alert("Logged out successfully.");
  closeLogoutModal();
  window.location.href = "/"; // Redirect to login page
}

// Load saved language preference on page load
document.addEventListener("DOMContentLoaded", function() {

  const deleteBtn = document.querySelector('.delete-account-box');
  if (deleteBtn) {
    deleteBtn.addEventListener('click', function(e) {
      e.preventDefault();
      const email = prompt("Please enter your email address to confirm account deletion:");
      if (email) {
        deleteAccount(email);
      }
    });
  }
});

function deleteAccount(email) {
  if (confirm("Are you sure you want to delete your account? This action cannot be undone.")) {
    fetch("/delete-account", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({ email: email }),
    })
      .then((response) => response.json())
      .then((data) => {
        if (data.success) {
          alert("Account deleted successfully.");
          localStorage.removeItem('isLoggedIn');
          window.location.href = "/";
        } else {
          alert("Error deleting account: " + (data.message || "Unknown error"));
        }
      })
      .catch((error) => {
        console.error("Error during account deletion fetch:", error);
        alert("Server connection error. Please check if server is running.");
      });
  }
}

// Function to initialize a custom multi-select dropdown with checkboxes
function initializeCustomMultiSelect(selectId, displayId, dropdownId) {
    const originalSelect = document.getElementById(selectId);
    const displayElement = document.getElementById(displayId);
    const dropdownElement = document.getElementById(dropdownId);

    if (!originalSelect || !displayElement || !dropdownElement) {
        console.error(`Could not find all elements for custom multi-select: ${selectId}, ${displayId}, ${dropdownId}`);
        return;
    }

    // Hide the original select element
    originalSelect.style.display = 'none';

    // Populate the dropdown with checkboxes
    function populateDropdown() {
        dropdownElement.innerHTML = ''; // Clear previous content
        Array.from(originalSelect.options).forEach(option => {
            const checkboxContainer = document.createElement('label');
            checkboxContainer.className = 'custom-multi-select-option';

            const checkbox = document.createElement('input');
            checkbox.type = 'checkbox';
            checkbox.value = option.value;
            checkbox.checked = option.selected; // Set initial checked state

            checkbox.addEventListener('change', () => {
                option.selected = checkbox.checked; // Update original select
                updateDisplay();
            });

            checkboxContainer.appendChild(checkbox);
            checkboxContainer.appendChild(document.createTextNode(option.textContent));
            dropdownElement.appendChild(checkboxContainer);
        });
    }

    // Update the display element with selected options
    function updateDisplay() {
        const selectedOptions = Array.from(originalSelect.selectedOptions).map(option => option.textContent);
        if (selectedOptions.length === 0) {
            displayElement.textContent = 'Select Skills';
            displayElement.classList.remove('has-selection');
        } else {
            displayElement.textContent = selectedOptions.join(', ');
            displayElement.classList.add('has-selection');
        }
    }

    // Toggle dropdown visibility
    displayElement.addEventListener('click', (event) => {
        event.stopPropagation(); // Prevent document click from closing immediately
        dropdownElement.style.display = dropdownElement.style.display === 'block' ? 'none' : 'block';
    });

    // Close dropdown if clicked outside
    document.addEventListener('click', (event) => {
        if (!dropdownElement.contains(event.target) && !displayElement.contains(event.target)) {
            dropdownElement.style.display = 'none';
        }
    });

    // Initial setup
    populateDropdown();
    updateDisplay();
}

function displaySuccessBalloon(message) {
    const successBalloon = document.getElementById('successMessageBalloon');
    if (successBalloon) {
        successBalloon.textContent = message;
        successBalloon.style.display = 'block';
        setTimeout(() => {
            successBalloon.classList.add('show');
        }, 10); // Small delay to trigger transition
        setTimeout(() => {
            successBalloon.classList.remove('show');
            successBalloon.addEventListener('transitionend', function handler() {
                successBalloon.style.display = 'none';
                successBalloon.removeEventListener('transitionend', handler);
            });
        }, 3000); // Show for 3 seconds
    }
}

document.addEventListener("DOMContentLoaded", function() {
    const sendOtpButton = document.getElementById('sendOtpButton');
    const verifyOtpButton = document.getElementById('verifyOtpButton');
    const otpInput = document.getElementById('otpInput');
    const otpStatusMsg = document.getElementById('otpStatusMsg');
    const emailInput = document.getElementById('email'); // Existing email input
    const submitButton = document.getElementById('submitButton');
    const registerForm = document.getElementById('registerForm');
    const successMessageBalloon = document.getElementById('successMessageBalloon');


    let isOtpVerified = false; // Flag to track OTP verification status

    // Initial state: OTP input visible but disabled, verify button hidden, submit button disabled
    // otpInput.style.display = 'none'; // Removed as HTML now makes it visible
    otpInput.disabled = true; // Keep disabled

    if (sendOtpButton) {
        sendOtpButton.addEventListener('click', async function() {
            const email = emailInput.value;

            if (!email) {
                otpStatusMsg.style.color = "#dc3545";
                otpStatusMsg.innerHTML = "Please enter your email address first.";
                return;
            }

            // Disable button and show loading
            sendOtpButton.disabled = true;
            otpStatusMsg.style.color = "#007bff";
            otpStatusMsg.innerHTML = "Sending OTP...";

            try {
                // Assuming a backend endpoint '/send-otp' exists
                const response = await fetch('/send-otp', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json'
                    },
                    body: JSON.stringify({ email: email })
                });
                const data = await response.json();

                if (data.success) {
                    otpStatusMsg.style.color = "#28a745";
                    otpStatusMsg.innerHTML = data.message || "OTP sent to your email!";
                    // otpInput.style.display = 'block'; // Removed, as OTP input is now visible by default
                    verifyOtpButton.style.display = 'block';
                    otpInput.disabled = false;
                    verifyOtpButton.disabled = false;
                } else {
                    otpStatusMsg.style.color = "#dc3545";
                    otpStatusMsg.innerHTML = "Error sending OTP: " + (data.message || "Unknown error");
                    sendOtpButton.disabled = false; // Re-enable send button on error
                }
            } catch (error) {
                otpStatusMsg.style.color = "#dc3545";
                otpStatusMsg.innerHTML = trans.networkError;
                console.error("Error sending OTP:", error);
                sendOtpButton.disabled = false; // Re-enable send button on error
            }
        });
    }

    if (verifyOtpButton) {
        verifyOtpButton.addEventListener('click', async function() {
            const email = emailInput.value;
            const otp = otpInput.value;

            if (!otp) {
                otpStatusMsg.style.color = "#dc3545";
                otpStatusMsg.innerHTML = "Please enter the OTP.";
                return;
            }

            // Disable button and show loading
            verifyOtpButton.disabled = true;
            otpStatusMsg.style.color = "#007bff";
            otpStatusMsg.innerHTML = "Verifying OTP...";

            try {
                // Assuming a backend endpoint '/verify-otp' exists
                const response = await fetch('/verify-otp', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json'
                    },
                    body: JSON.stringify({ email: email, otp: otp })
                });
                const data = await response.json();

                if (data.success) {
                    isOtpVerified = true;
                    otpStatusMsg.style.color = "#28a745";
                    otpStatusMsg.innerHTML = "OTP verified successfully! You can now proceed.";
                    submitButton.disabled = false; // Enable the main submit button
                    sendOtpButton.disabled = true; // Prevent re-sending OTP
                    otpInput.disabled = true; // Disable OTP input
                    verifyOtpButton.disabled = true; // Disable verify button

                    // Show success balloon message
                    displaySuccessBalloon("Your account is created successfully!");

                } else {
                    isOtpVerified = false;
                    otpStatusMsg.style.color = "#dc3545";
                    otpStatusMsg.innerHTML = "Your OTP is invalid, please try again."; 
                    verifyOtpButton.disabled = false; // Re-enable verify button on failure

                    // Show error balloon message
                    displaySuccessBalloon("Your OTP is invalid, please try again.");
                }
            } catch (error) {
                isOtpVerified = false;
                otpStatusMsg.style.color = "#dc3545";
                otpStatusMsg.innerHTML = "Network error or server unavailable during OTP verification.";
                console.error("Error verifying OTP:", error);
                verifyOtpButton.disabled = false; // Re-enable verify button on failure
                displaySuccessBalloon("Network error or server unavailable during OTP verification.");
            }
        });
    }

    // Initialize custom skills dropdown if elements exist
    if (document.getElementById('skills') && document.getElementById('skillsDisplay') && document.getElementById('skillsDropdown')) {
        initializeCustomMultiSelect('skills', 'skillsDisplay', 'skillsDropdown');
    }

    // Modify the form submission listener to handle JSON submission with new fields
    if (registerForm) {
        // Inject Start/End Year fields if they don't exist
        if (!document.getElementById('course')) {
            const courseRow = document.createElement('div');
            courseRow.className = 'form-row';
            courseRow.innerHTML = `
                <div style="flex: 1;">
                    <label for="course" style="display:block; margin-bottom:5px; font-weight:bold;">Course / Degree</label>
                    <select id="course" name="course" style="width:100%; padding:12px; border-radius:8px; border:1px solid #d1d5db;">
                        <option value="">Select Course</option>
                        <option value="B.Tech">B.Tech</option>
                        <option value="Diploma">Diploma</option>
                        <option value="Phyto">Phyto</option>
                        <option value="Agriculture">Agriculture</option>
                        <option value="Other">Other</option>
                    </select>
                </div>
            `;
            if (submitButton && submitButton.parentNode) submitButton.parentNode.insertBefore(courseRow, submitButton);
        }

        if (!document.getElementById('startYear')) {
            const yearRow = document.createElement('div');
            yearRow.className = 'form-row';
            yearRow.innerHTML = `
                <div style="flex: 1;">
                    <label for="startYear" style="display:block; margin-bottom:5px; font-weight:bold;">Start Year</label>
                    <input type="number" id="startYear" name="startYear" placeholder="YYYY (e.g. 2020)" required 
                        style="width:100%; padding:12px; border-radius:8px; border:1px solid #d1d5db;">
                </div>
                <div style="flex: 1;">
                    <label for="endYear" style="display:block; margin-bottom:5px; font-weight:bold;">End Year (Pass out)</label>
                    <input type="number" id="endYear" name="endYear" placeholder="YYYY (e.g. 2024)" required 
                        style="width:100%; padding:12px; border-radius:8px; border:1px solid #d1d5db;">
                </div>
            `;
            
            // Insert before the submit button
            if (submitButton && submitButton.parentNode) {
                submitButton.parentNode.insertBefore(yearRow, submitButton);
            } else {
                registerForm.appendChild(yearRow);
            }
        }

        registerForm.onsubmit = function(e) {
            e.preventDefault(); // Prevent default HTML submission

            // Our OTP check
            if (submitButton.disabled && !isOtpVerified) {
                otpStatusMsg.style.color = "#dc3545";
                otpStatusMsg.innerHTML = "Please verify OTP before submitting.";
                return;
            }

            // Gather form data
            const formData = new FormData(registerForm);
            const data = Object.fromEntries(formData.entries());

            // Handle Skills (custom multi-select)
            const selectedSkills = Array.from(document.querySelectorAll('.custom-multi-select-option input[type="checkbox"]:checked'))
                                        .map(cb => cb.value);
            if (selectedSkills.length > 0) {
                data.skills = selectedSkills;
            } else {
                data.skills = [];
            }

            // Send JSON to backend
            fetch('/create-account', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify(data)
            })
            .then(response => response.json())
            .then(result => {
                if (result.success) {
                    displaySuccessBalloon("Account created successfully!");
                    setTimeout(() => {
                        window.location.href = "/"; // Redirect to login
                    }, 2000);
                } else {
                    alert("Error: " + result.message);
                }
            })
            .catch(error => {
                console.error("Error creating account:", error);
                alert("Server connection error");
            });
        };
    }


    // When account type changes, reset OTP verification status
    document.getElementById('create-account-box').addEventListener('click', function() {
        formMode = 'create';
        resetOtpState();
    });

    document.getElementById('update-account-box').addEventListener('click', function() {
        formMode = 'update';
        resetOtpState();
    });

    document.getElementById('delete-account-box').addEventListener('click', function() {
        resetOtpState();
    });

    function resetOtpState() {
        isOtpVerified = false;
        otpStatusMsg.innerHTML = "";
        otpInput.value = "";
        otpInput.style.display = 'block'; // Make it visible again
        otpInput.disabled = true;
        verifyOtpButton.style.display = 'none';
        verifyOtpButton.disabled = true;
        sendOtpButton.disabled = false; // Re-enable send button
        submitButton.disabled = true; // Disable submit button
    }
});

// ================= CHAT AUTO-SCROLL =================
// Automatically scroll to the bottom of chat containers
document.addEventListener("DOMContentLoaded", function() {
    const chatContainers = document.querySelectorAll('.chat-messages, .chat-box, .message-container, .chat-history, .msg-page');
    chatContainers.forEach(container => {
        // Scroll to bottom to show latest messages
        container.scrollTop = container.scrollHeight;
    });
});

// ================= FLOATING SCROLL BUTTON =================
document.addEventListener("DOMContentLoaded", function() {
    // Check if we are on a page with chat
    if (document.querySelector('.chat-box') || document.querySelector('.chat-messages')) {
        const btn = document.createElement("button");
        btn.innerHTML = "⬇️";
        btn.title = "Scroll to Bottom";
        btn.style.cssText = "position:fixed; bottom:30px; right:30px; z-index:9999; background:#f5067d; color:white; border:none; border-radius:50%; width:50px; height:50px; font-size:24px; cursor:pointer; box-shadow:0 4px 15px rgba(0,0,0,0.3); transition: transform 0.2s;";
        btn.onmouseover = () => btn.style.transform = "scale(1.1)";
        btn.onmouseout = () => btn.style.transform = "scale(1)";
        btn.onclick = () => {
            const content = document.querySelector('.main-content') || window;
            content.scrollTo({ top: content.scrollHeight || document.body.scrollHeight, behavior: 'smooth' });
        };
        document.body.appendChild(btn);
    }
});

// ================= CHECK URL FOR CHAT REDIRECT =================
document.addEventListener("DOMContentLoaded", function() {
    const params = new URLSearchParams(window.location.search);
    const openChat = params.get('open_chat');
    const targetEmail = params.get('email');

    if (openChat === 'true' && targetEmail) {
        console.log("🔗 Direct link detected. Opening chat for:", targetEmail);
        // Small delay to ensure DOM is ready
        setTimeout(() => {
            openChatBox(targetEmail, 'Student/Alumni');
        }, 500);
    }
});

// ================= LOAD PROFILES FUNCTION =================
function loadProfiles() {
    const container = document.getElementById('profiles-container');
    if (!container) {
        console.log("Profiles container not found. Please ensure you have <div id='profiles-container'></div> in your HTML.");
        return;
    }
    
    container.innerHTML = '<div style="text-align:center; padding:20px; font-size:18px;">Loading profiles...</div>';

    fetch('/get-all-profiles')
        .then(response => response.json())
        .then(data => {
            container.innerHTML = '';
            if (data.success && data.profiles && data.profiles.length > 0) {
                // Create a flex container for cards
                const flexContainer = document.createElement('div');
                flexContainer.style.cssText = "display: flex; flex-wrap: wrap; gap: 25px; justify-content: center; padding: 20px;";
                
                data.profiles.forEach(profile => {
                    const card = document.createElement('div');
                    card.className = 'profile-card';
                    // Styling for the card
                    card.style.cssText = "border: 1px solid #e0e0e0; border-radius: 12px; padding: 20px; width: 300px; background: #fff; box-shadow: 0 5px 15px rgba(0,0,0,0.08); transition: transform 0.3s ease; display: flex; flex-direction: column; align-items: center; position: relative; overflow: hidden;";
                    
                    // Hover effect
                    card.onmouseover = function() { this.style.transform = "translateY(-8px)"; this.style.boxShadow = "0 12px 20px rgba(0,0,0,0.15)"; };
                    card.onmouseout = function() { this.style.transform = "translateY(0)"; this.style.boxShadow = "0 5px 15px rgba(0,0,0,0.08)"; };

                    // Photo handling
                    const photoUrl = profile.profilePhoto || 'static/images/default-profile.png'; 
                    
                    // Skills processing
                    let skillsStr = 'None';
                    if (Array.isArray(profile.skills) && profile.skills.length > 0) {
                        skillsStr = profile.skills.join(', ');
                    } else if (profile.skills) {
                        skillsStr = profile.skills;
                    }

                    // Check if this profile belongs to the logged-in user
                    const currentUserEmail = localStorage.getItem('userEmail');
                    const profileEmail = profile.email || profile.Email;
                    let ownerActions = '';
                    
                    if (currentUserEmail && profileEmail && currentUserEmail.trim().toLowerCase() === profileEmail.trim().toLowerCase()) {
                        ownerActions = `
                            <div style="margin-top: 10px; display: flex; gap: 10px;">
                                <button onclick="openDocumentModalWithEmail('${profileEmail}')" style="flex: 1; padding: 10px; background-color: #ffc107; color: #333; border: none; border-radius: 5px; cursor: pointer; font-weight: bold; transition: background 0.3s;">✏️ Edit</button>
                                <button onclick="deleteAccount('${profileEmail}')" style="flex: 1; padding: 10px; background-color: #dc3545; color: white; border: none; border-radius: 5px; cursor: pointer; font-weight: bold; transition: background 0.3s;">🗑️ Delete</button>
                            </div>
                        `;
                    }

                    card.innerHTML = `
                        <div style="width: 130px; height: 130px; margin-bottom: 15px; border-radius: 50%; overflow: hidden; border: 4px solid #f5067d; box-shadow: 0 4px 8px rgba(0,0,0,0.1);">
                            <img src="${photoUrl}" alt="${profile.fullName}" style="width: 100%; height: 100%; object-fit: cover;" onerror="this.src='https://via.placeholder.com/150?text=User'">
                        </div>
                        <h3 style="margin: 0 0 5px 0; color: #2c3e50; font-size: 1.4em; font-weight: 600;">${profile.fullName || profile.Name || 'Student'}</h3>
                        <p style="margin: 0 0 15px 0; color: #f5067d; font-size: 0.95em; font-weight: 500;">${profile.developerType || profile.Domain || 'Student'}</p>
                        
                        <div style="width: 100%; text-align: left; font-size: 0.95em; color: #555; border-top: 1px solid #eee; padding-top: 15px; line-height: 1.6;">
                            <p style="margin: 5px 0;"><strong>📧 Email:</strong> ${profile.email || profile.Email || 'N/A'}</p>
                            <p style="margin: 5px 0;"><strong>🎓 College:</strong> ${profile.collegeName || 'N/A'}</p>
                            <p style="margin: 5px 0;"><strong>📚 Branch:</strong> ${profile.branch || profile.Branch || 'N/A'}</p>
                            <p style="margin: 5px 0;"><strong>📅 Batch:</strong> ${profile.batch || profile.Batch || 'N/A'}</p>
                            <p style="margin: 5px 0;"><strong>🛠 Skills:</strong> <span style="color: #666;">${skillsStr}</span></p>
                            <button onclick="openChatBox('${profile.email || profile.Email}', '${profile.fullName || profile.Name}')" style="margin-top: 15px; width: 100%; padding: 10px; background-color: #28a745; color: white; border: none; border-radius: 5px; cursor: pointer; font-weight: bold; font-size: 1em; transition: background 0.3s;">💬 Chat / Message</button>
                            ${ownerActions}
                        </div>
                    `;
                    flexContainer.appendChild(card);
                });
                container.appendChild(flexContainer);
            } else {
                container.innerHTML = '<div style="text-align:center; padding:20px; color: #666;">No profiles found.</div>';
            }
        })
        .catch(error => {
            console.error('Error loading profiles:', error);
            container.innerHTML = '<div style="text-align:center; color:red; padding:20px;">Error loading profiles. Please check server connection.</div>';
        });
}

// ================= OPEN DOCUMENT MODAL WITH EMAIL =================
window.openDocumentModalWithEmail = function(email) {
    const modal = document.getElementById("document-modal");
    formMode = 'update'; // Set mode to update when editing from profile
    if (modal) {
        modal.style.display = "block";
        // Try to find email input in the form inside the modal
        const emailInput = modal.querySelector('input[name="email"]') || modal.querySelector('input[name="Email"]');
        if (emailInput) {
            emailInput.value = email;
            // Trigger change event just in case
            emailInput.dispatchEvent(new Event('change'));
        }
        // Scroll to modal
        modal.scrollIntoView({ behavior: 'smooth', block: 'center' });
    } else {
        alert("Document modal not found.");
    }
};

// ================= OPEN CHAT BOX FUNCTION =================
window.openChatBox = function(recipientEmail, recipientName) {
    // Check if user is logged in
    const isLoggedIn = localStorage.getItem('isLoggedIn');
    const senderEmail = localStorage.getItem('userEmail');

    if (isLoggedIn !== 'true' || !senderEmail) {
        alert("Please login first to send messages.");
        // Scroll to login
        document.querySelector('.login-card')?.scrollIntoView({ behavior: 'smooth', block: 'center' });
        return;
    }

    // Remove existing chat box if any
    const existingBox = document.getElementById('floating-chat-box');
    if (existingBox) existingBox.remove();

    // Create Chat Box HTML
    const chatBox = document.createElement('div');
    chatBox.id = 'floating-chat-box';
    chatBox.style.cssText = "position: fixed; bottom: 20px; right: 20px; width: 320px; background: white; border-radius: 10px; box-shadow: 0 5px 25px rgba(0,0,0,0.2); z-index: 10000; overflow: hidden; font-family: Arial, sans-serif; border: 1px solid #ddd;";

    chatBox.innerHTML = `
        <div style="background: #007bff; color: white; padding: 12px 15px; display: flex; justify-content: space-between; align-items: center;">
            <span style="font-weight: bold;">Chat with ${recipientName}</span>
            <button onclick="document.getElementById('floating-chat-box').remove()" style="background: none; border: none; color: white; font-size: 18px; cursor: pointer;">&times;</button>
        </div>
        <div id="chat-history-area" style="height: 250px; padding: 15px; overflow-y: auto; background: #f9f9f9; display: flex; flex-direction: column; gap: 10px;">
            <div style="text-align: center; color: #888; font-size: 12px; margin-top: 10px;">Start of conversation</div>
        </div>
        <div style="padding: 10px; border-top: 1px solid #eee; display: flex; gap: 5px; background: white;">
            <input type="text" id="chat-input-msg" placeholder="Type a message..." style="flex: 1; padding: 8px; border: 1px solid #ddd; border-radius: 4px; outline: none;">
            <button id="send-chat-btn" style="background: #007bff; color: white; border: none; padding: 8px 15px; border-radius: 4px; cursor: pointer;">➤</button>
        </div>
    `;

    document.body.appendChild(chatBox);

    // Handle Send
    const sendBtn = document.getElementById('send-chat-btn');
    const input = document.getElementById('chat-input-msg');
    const history = document.getElementById('chat-history-area');

    function sendMessage() {
        const msg = input.value.trim();
        if (!msg) return;

        // Append user message locally
        const userBubble = document.createElement('div');
        userBubble.style.cssText = "align-self: flex-end; background: #007bff; color: white; padding: 8px 12px; border-radius: 15px 15px 0 15px; max-width: 80%; font-size: 14px;";
        userBubble.textContent = msg;
        history.appendChild(userBubble);
        history.scrollTop = history.scrollHeight;

        input.value = '';
        input.disabled = true; // Disable while sending

        // Send to Backend
        fetch('/send-chat-notification', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                recipient_email: recipientEmail,
                sender_email: senderEmail,
                sender_name: "Student/Alumni", // Ideally fetch real name from session
                message: msg
            })
        })
        .then(res => res.json())
        .then(data => {
            input.disabled = false;
            input.focus();
            if (data.success) {
                const sysMsg = document.createElement('div');
                sysMsg.style.cssText = "align-self: center; color: #28a745; font-size: 11px; margin-top: 5px;";
                sysMsg.textContent = "✓ Notification sent to email";
                history.appendChild(sysMsg);
            }
        })
        .catch(err => {
            input.disabled = false;
            console.error(err);
        });
    }

    sendBtn.onclick = sendMessage;
    input.onkeypress = (e) => { if (e.key === 'Enter') sendMessage(); };
};

// Initialize profile loader
document.addEventListener("DOMContentLoaded", function() {
    // If there is a link to view profiles, attach click handler
    const viewProfilesLink = document.getElementById('view-profiles-link'); // Ensure your HTML has this ID for the menu option
    if (viewProfilesLink) {
        viewProfilesLink.addEventListener('click', function(e) {
            e.preventDefault();
            loadProfiles();
        });
    }

    // Post Job Link Handler
    const postJobLink = document.getElementById('post-job-link');
    if (postJobLink) {
        postJobLink.addEventListener('click', function(e) {
            e.preventDefault();
            loadJobPostForm();
        });
    }

    // View Jobs Link Handler (if you add one in your menu)
    const viewJobsLink = document.getElementById('view-jobs-link');
    if (viewJobsLink) {
        viewJobsLink.addEventListener('click', function(e) {
            e.preventDefault(); 
            loadJobs();
        });
    }

    // Jobs Card Button (Dashboard Card)
    const jobsCardBtn = document.getElementById('jobs-card-btn'); 
    if (jobsCardBtn) {
        jobsCardBtn.addEventListener('click', function(e) {
            e.preventDefault(); 
            console.log("Loading jobs from dashboard card...");
            loadJobs();
        });
    }
    
    // Also try to load immediately if the container exists on the page
    if (document.getElementById('profiles-container')) {
        loadProfiles();
    }
});

// ================= LOAD JOB POST FORM =================
window.loadJobPostForm = function() {
    // Target the container where profiles are usually shown, or a specific one
    let targetContainer = document.getElementById('profiles-container');
    if (!targetContainer) return;

    const userEmail = localStorage.getItem('userEmail') || '';

    targetContainer.innerHTML = `
        <div class="job-post-wrapper">
            <div class="job-post-card">
                <div class="job-header">
                    <h2>📢 Post a Job / Internship</h2>
                    <p>Share opportunities with your juniors and peers.</p>
                    <h2>📢 Post a New Opportunity</h2>
                    <p>Help your peers find their next big break.</p>
                    <button onclick="loadJobs()" style="margin-top:10px; background:none; border:1px solid #f5067d; color:#f5067d; padding:5px 10px; border-radius:5px; cursor:pointer;">View All Posted Jobs</button>
                </div>
                <form id="job-post-form">
                    <div class="form-group">
                        <label>Your Email</label>
                        <input type="email" name="email" value="${userEmail}" readonly style="background-color: #f9f9f9; cursor: not-allowed; color: #555;">
                    </div>
                    <input type="hidden" name="email" value="${userEmail}">
                    
                    <div class="form-row-split">
                        <div class="form-group">
                            <label>Job Title</label>
                            <input type="text" name="jobTitle" placeholder="e.g. Web Developer Intern" required>
                            <label>🏢 Company Name</label>
                            <input type="text" name="company" placeholder="e.g. Google, Microsoft" required>
                        </div>
                        <div class="form-group">
                            <label>Company Name</label>
                            <input type="text" name="company" placeholder="e.g. Google" required>
                            <label>💼 Job Title</label>
                            <input type="text" name="jobTitle" placeholder="e.g. Software Engineer Intern" required>
                        </div>
                    </div>

                    <div class="form-row-split">
                        <div class="form-group">
                            <label>Location</label>
                            <input type="text" name="location" placeholder="e.g. Remote / Bangalore" required>
                            <label>📍 Location</label>
                            <input type="text" name="location" placeholder="e.g. Bangalore, Remote" required>
                        </div>
                        <div class="form-group">
                            <label>Last Date to Apply</label>
                            <label>⏳ Deadline</label>
                            <input type="date" name="lastDate" required>
                        </div>
                    </div>

                    <div class="form-group">
                        <label>Type</label>
                        <label>📂 Type</label>
                        <select name="jobType">
                            <option value="Internship">Internship</option>
                            <option value="Full Time">Full Time</option>
                            <option value="Part Time">Part Time</option>
                            <option value="Contract">Contract</option>
                        </select>
                    </div>

                    <div class="form-group">
                        <label>Description</label>
                        <textarea name="description" rows="5" placeholder="Key responsibilities, skills required, and perks..." required></textarea>
                        <label>📝 Job Description</label>
                        <textarea name="description" rows="4" placeholder="Briefly describe the role, skills required, and eligibility..." required></textarea>
                    </div>

                    <div class="form-group">
                        <label>Apply Link or Email</label>
                        <input type="text" name="applyLink" placeholder="https://careers.company.com or hr@company.com" required>
                        <label>🔗 Application Link / Email</label>
                        <input type="text" name="applyLink" placeholder="https://careers.google.com or hr@example.com" required>
                    </div>

                    <button type="submit" class="submit-job-btn">🚀 Post Opportunity</button>
                    <button type="submit" class="submit-job-btn">🚀 Post & Notify All Students</button>
                </form>
            </div>
        </div>
    `;

    // Attach submit handler
    document.getElementById('job-post-form').addEventListener('submit', function(e) {
        e.preventDefault();
        const formData = new FormData(this);
        const data = Object.fromEntries(formData.entries());
        
        // Basic validation
        if(!data.jobTitle || !data.company) {
            alert("Please fill in all required fields.");
            return;
        }

        // Send to backend
        fetch('/post-job', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(data)
        })
        .then(res => res.json())
        .then(result => {
            if(result.success) {
                alert("Job Posted Successfully! 🚀");
                // Optionally reload profiles or clear form
                this.reset();
                loadJobs(); // Switch to jobs view to see the new post
            } else {
                alert("Error: " + (result.message || "Failed to post job"));
            }
        })
        .catch(err => {
            console.error(err);
            alert("Server Error. Please try again.");
        });
    });
};

// ================= LOAD JOBS FUNCTION =================
window.loadJobs = function() {
    const container = document.getElementById('profiles-container');
    if (!container) return;

    container.innerHTML = '<div style="text-align:center; padding:20px; font-size:18px;">Loading opportunities...</div>';

    fetch('/get-jobs')
        .then(response => response.json())
        .then(data => {
            container.innerHTML = '';
            if (data.success && data.jobs && data.jobs.length > 0) {
                // Create header
                const header = document.createElement('div');
                header.style.cssText = "width: 100%; text-align: center; margin-bottom: 20px;";
                header.innerHTML = `
                    <h2 style="color: #333;">🚀 Active Jobs & Internships</h2>                    <button onclick="loadJobPostForm()" style="background: #f5067d; color: white; border: none; padding: 8px 15px; border-radius: 5px; cursor: pointer; font-weight: bold; margin-top: 10px;">+ Post New Job</button>
                `;
                container.appendChild(header);

                const flexContainer = document.createElement('div');
                flexContainer.style.cssText = "display: flex; flex-wrap: wrap; gap: 25px; justify-content: center; padding: 20px;";

                data.jobs.forEach(job => {
                    const card = document.createElement('div');
                    card.className = 'job-card';
                    card.style.cssText = "border: 1px solid #e0e0e0; border-radius: 12px; padding: 20px; width: 350px; background: #fff; box-shadow: 0 5px 15px rgba(0,0,0,0.08); transition: transform 0.3s ease; display: flex; flex-direction: column; position: relative; overflow: hidden;";
                    
                    card.onmouseover = function() { this.style.transform = "translateY(-5px)"; this.style.boxShadow = "0 12px 20px rgba(0,0,0,0.15)"; };
                    card.onmouseout = function() { this.style.transform = "translateY(0)"; this.style.boxShadow = "0 5px 15px rgba(0,0,0,0.08)"; };

                    const postedDate = job.postedAt ? new Date(job.postedAt).toLocaleDateString() : 'Recently';

                    card.innerHTML = `
                        <div style="border-bottom: 1px solid #eee; padding-bottom: 10px; margin-bottom: 10px;">
                            <h3 style="margin: 0; color: #333; font-size: 1.2em;">${job.jobTitle}</h3>
                            <p style="margin: 5px 0 0; color: #f5067d; font-weight: bold;">${job.company}</p>
                        </div>
                        <div style="flex: 1; color: #555; font-size: 0.9em; line-height: 1.5;">
                            <p><strong>📍 Location:</strong> ${job.location}</p>
                            <p><strong>📂 Type:</strong> ${job.jobType}</p>
                            <p><strong>⏳ Deadline:</strong> ${job.lastDate}</p>
                            <p style="margin-top: 10px; display: -webkit-box; -webkit-line-clamp: 3; -webkit-box-orient: vertical; overflow: hidden;">${job.description}</p>
                        </div>
                        <div style="margin-top: 15px;">
                            <a href="${job.applyLink.includes('@') ? 'mailto:' + job.applyLink : job.applyLink}" target="_blank" style="display: block; width: 100%; padding: 10px; background: #f5067d; color: white; text-align: center; text-decoration: none; border-radius: 5px; font-weight: bold;">🚀 Apply Now</a>
                            <p style="text-align: center; font-size: 0.8em; color: #999; margin-top: 5px;">Posted: ${postedDate}</p>
                        </div>
                    `;
                    flexContainer.appendChild(card);
                });
                container.appendChild(flexContainer);
            } else {
                container.innerHTML = `
                    <div style="text-align:center; padding:40px; color: #666;">
                        <h3>No active job postings found.</h3>
                        <p>Be the first to post an opportunity!</p>
                        <button onclick="loadJobPostForm()" style="background: #f5067d; color: white; border: none; padding: 10px 20px; border-radius: 5px; cursor: pointer; font-weight: bold; margin-top: 10px;">+ Post Job</button>
                    </div>`;
            }
        })
        .catch(error => {
            console.error('Error loading jobs:', error);
            container.innerHTML = '<div style="text-align:center; color:red; padding:20px;">Error loading jobs.</div>';
        });
};

// ================= LOGIN / REGISTER TOGGLE =================
function showLoginForm() {
    document.getElementById('login-section').classList.remove('hidden');
    document.getElementById('register-section').classList.add('hidden');
    
    document.getElementById('btn-show-login').classList.add('text-pink-600', 'border-b-2', 'border-pink-600');
    document.getElementById('btn-show-login').classList.remove('text-gray-500');
    
    document.getElementById('btn-show-register').classList.add('text-gray-500');
    document.getElementById('btn-show-register').classList.remove('text-pink-600', 'border-b-2', 'border-pink-600');
}

function showRegisterForm() {
    document.getElementById('login-section').classList.add('hidden');
    document.getElementById('register-section').classList.remove('hidden');
    
    document.getElementById('btn-show-register').classList.add('text-pink-600', 'border-b-2', 'border-pink-600');
    document.getElementById('btn-show-register').classList.remove('text-gray-500');
    
    document.getElementById('btn-show-login').classList.add('text-gray-500');
    document.getElementById('btn-show-login').classList.remove('text-pink-600', 'border-b-2', 'border-pink-600');
}

function registerUser() {
    const name = document.getElementById('reg-name')?.value?.trim();
    const regNo = document.getElementById('reg-no')?.value?.trim();
    const dob = document.getElementById('reg-dob')?.value;
    const year = document.getElementById('reg-year')?.value;
    const email = document.getElementById('reg-email')?.value?.trim().toLowerCase();
    const password = document.getElementById('reg-password')?.value;
    const confirmPassword = document.getElementById('reg-confirm-password')?.value;


    if (!name || !regNo || !dob || !year || !email || !password || !confirmPassword) {
        alert("Please fill all fields.");
        return;
    }

    if (password !== confirmPassword) {
        alert("Passwords do not match.");
        return;
    }

    const data = {
        fullName: name,
        registrationNumber: regNo,
        dob: dob,
        currentYear: year,
        email: email,
        password: password,
        mode: 'create'
    };

    fetch('/create-account', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(data)
    })
        .then(res => res.json())
        .then(result => {
            if (result.success) {
                alert("Registration Successful! Please Login.");
                showLoginForm();
                document.getElementById('email').value = email; // Auto-fill login email
                document.getElementById('password').value = password; // Keep same password ready for login
            } else {
                alert("Registration Failed: " + result.message);
            }
        })
        .catch(err => {
            console.error(err);
            alert("Server error during registration.");
        });
}

document.addEventListener("DOMContentLoaded", function() {
    // Add "Pass out" option to Select Year
    const yearSelect = document.getElementById('reg-year');
    if (yearSelect) {
        const option = document.createElement("option");
        option.text = "Pass out";
        option.value = "Pass out";
        yearSelect.add(option);
    }
});

// Function to handle Password Reset (Forgot Password)
function resetPassword() {
    // Get elements with fallbacks for common ID variations
    const emailEl = document.getElementById('fp-email') || document.getElementById('email');
    const otpEl = document.getElementById('fp-otp') || document.getElementById('otp'); 
    const passEl = document.getElementById('fp-new-password') || document.getElementById('newPassword');

    const email = emailEl ? emailEl.value.trim() : "";
    const otp = otpEl ? otpEl.value.trim() : "";
    const newPassword = passEl ? passEl.value.trim() : "";

    if (!email || !otp || !newPassword) {
        let missing = [];
        if (!email) missing.push("Email");
        if (!otp) missing.push("OTP");
        if (!newPassword) missing.push("New Password");
        alert("Please fill all fields: " + missing.join(", "));
        return;
    }

    fetch('/reset-password', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email: email, otp: otp, newPassword: newPassword })
    })
    .then(res => res.json())
    .then(data => {
        if (data.success) {
            alert("Password reset successfully! Please login with your new password.");
            // Close modal if exists or redirect
            window.location.href = "/";
        } else {
            alert("Failed: " + data.message);
        }
    })
    .catch(err => alert("Server error: " + err));
}
