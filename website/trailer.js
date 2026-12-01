// Load the third-party player only after an explicit visitor action.
// With JavaScript disabled, the poster remains a normal YouTube link.
(() => {
  const trigger = document.getElementById("trailer-play");
  const player = document.getElementById("trailer-player");
  if (!trigger || !player) return;
  trigger.addEventListener("click", (event) => {
    if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey || event.button !== 0) return;
    event.preventDefault();
    const frame = document.createElement("iframe");
    frame.src = "https://www.youtube-nocookie.com/embed/IYTdI7sJV00?autoplay=1";
    frame.title = "ViceHex – GTA VI Save Editor & Converter launch trailer";
    frame.allow = "accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share";
    frame.allowFullscreen = true;
    frame.referrerPolicy = "strict-origin-when-cross-origin";
    player.replaceChildren(frame);
    frame.focus();
  });
})();
