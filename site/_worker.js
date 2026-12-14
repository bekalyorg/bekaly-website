// Public site withdrawn. No paths, including static assets, are served.
export default {
  async fetch(request) {
    return new Response(null, {
      status: 410,
      statusText: "Gone",
      headers: {
        "Content-Type": "text/plain; charset=utf-8",
        "Cache-Control": "no-store, max-age=0",
        "X-Robots-Tag": "noindex, nofollow, noarchive",
        "X-Content-Type-Options": "nosniff"
      }
    })
  }
}
