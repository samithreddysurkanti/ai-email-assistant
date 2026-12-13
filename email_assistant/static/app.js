// Small conveniences only. Pasting, saving and approving also work without JavaScript.

const SAMPLE = `From: Maya Lopez <maya@example.com>
Subject: Re: Spring campaign

Hi team,

Thanks for reaching out about the spring campaign. I would love to take part!
I have 45,000 followers on Instagram and can deliver 2 reels in March.
Please send me the next steps.

Best,
Maya Lopez`;

// Dashboard: character counter and sample email
const emailBox = document.querySelector("#email_text");
if (emailBox) {
  const counter = document.querySelector("#counter");
  const updateCounter = () => {
    counter.textContent = `${emailBox.value.length.toLocaleString()} / ${emailBox.maxLength.toLocaleString()} characters`;
  };
  emailBox.addEventListener("input", updateCounter);
  document.querySelector("#use-sample").addEventListener("click", () => {
    emailBox.value = SAMPLE;
    updateCounter();
    emailBox.focus();
  });
  updateCounter();
}

// Dashboard: filter table rows by status
const filters = document.querySelectorAll(".filter");
filters.forEach((button) => {
  button.addEventListener("click", () => {
    filters.forEach((other) => other.setAttribute("aria-pressed", other === button));
    let visible = 0;
    document.querySelectorAll("tbody tr").forEach((row) => {
      row.hidden = button.dataset.status !== "" && row.dataset.status !== button.dataset.status;
      if (!row.hidden) visible += 1;
    });
    const noMatches = document.querySelector("#no-matches");
    if (noMatches) noMatches.hidden = visible > 0;
  });
});

// Show progress and prevent double clicks while waiting for the AI
document.querySelectorAll("form[data-loading]").forEach((form) => {
  const button = form.querySelector("button:not([type=button])");
  const originalText = button.textContent;
  form.addEventListener("submit", () => {
    button.disabled = true;
    button.textContent = form.dataset.loading;
  });
  // Restore the button if the user returns with the browser's Back button.
  window.addEventListener("pageshow", () => {
    button.disabled = false;
    button.textContent = originalText;
  });
});

// Detail page: copy an approved reply
const copyButton = document.querySelector("#copy-reply");
if (copyButton) {
  copyButton.addEventListener("click", async () => {
    const reply = document.querySelector("#reply");
    try {
      await navigator.clipboard.writeText(reply.value);
      copyButton.textContent = "Copied";
    } catch {
      reply.select(); // Clipboard blocked: select the text so Ctrl+C works.
      copyButton.textContent = "Press Ctrl+C to copy";
    }
  });
}
