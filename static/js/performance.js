/*
 * performance.js - figure lightbox of the Performance page.
 *
 * Clicking a figure opens it enlarged. Close with the ✕ button,
 * a click outside the image, or the Esc key.
 */

"use strict";

const lightbox = document.getElementById("lightbox");
const lightboxImg = document.getElementById("lightbox-img");
const lightboxCaption = document.getElementById("lightbox-caption");
const lightboxClose = document.getElementById("lightbox-close");

/** Show one figure enlarged. */
function openLightbox(src, caption) {
  lightboxImg.src = src;
  lightboxImg.alt = caption;
  lightboxCaption.textContent = caption;
  lightbox.hidden = false;
  document.body.style.overflow = "hidden";      // stop the page scrolling behind the lightbox
  lightboxClose.focus();
}

function closeLightbox() {
  lightbox.hidden = true;
  document.body.style.overflow = "";
}

document.querySelectorAll(".figure-btn").forEach((btn) => {
  btn.addEventListener("click", () => openLightbox(btn.dataset.src, btn.dataset.caption));
});
lightboxClose.addEventListener("click", closeLightbox);
lightbox.addEventListener("click", (e) => { if (e.target === lightbox) closeLightbox(); });   // click outside
document.addEventListener("keydown", (e) => { if (e.key === "Escape" && !lightbox.hidden) closeLightbox(); });
