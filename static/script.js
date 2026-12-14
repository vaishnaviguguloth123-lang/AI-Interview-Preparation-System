
// ==================================
// INTERVIEWPRO - JAVASCRIPT
// ==================================

document.addEventListener("DOMContentLoaded", function () {

    // Registration form validation
    const registerForm = document.querySelector(
        'form[data-form="register"]'
    );

    if (registerForm) {
        registerForm.addEventListener("submit", function (event) {

            const password = registerForm.querySelector(
                'input[name="password"]'
            );

            if (password && password.value.length < 8) {
                event.preventDefault();
                alert("Password must contain at least 8 characters.");
            }
        });
    }

    // Prevent accidental empty interview answers
    const answerForm = document.querySelector(
        'form[data-form="answer"]'
    );

    if (answerForm) {
        answerForm.addEventListener("submit", function (event) {

            const answer = answerForm.querySelector(
                'textarea[name="answer"]'
            );

            if (!answer || !answer.value.trim()) {
                event.preventDefault();
                alert("Please enter your interview answer.");
            }
        });
    }

    // Display current year in footer
    const yearElement = document.getElementById("current-year");

    if (yearElement) {
        yearElement.textContent = new Date().getFullYear();
    }

    console.log("InterviewPro JavaScript loaded successfully!");
});
