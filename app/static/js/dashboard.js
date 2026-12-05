document.addEventListener('DOMContentLoaded', () => {
  // "Change photo": open the hidden file input, then preview the chosen image.
  const button = document.getElementById('change-photo-btn');
  const input = document.getElementById('photo');
  const preview = document.getElementById('photo-preview');
  const filename = document.getElementById('photo-filename');

  if (!button || !input) return;

  button.addEventListener('click', () => input.click());

  input.addEventListener('change', () => {
    const file = input.files[0];
    if (!file) return;
    preview.src = URL.createObjectURL(file);
    filename.textContent = file.name + ' (click "Save changes" to upload)';
  });
});
