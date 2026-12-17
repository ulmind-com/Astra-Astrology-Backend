"""Hand-crafted, ultra-aesthetic, and animated email templates.

Inspired by the calm, mindful, human-centric design of Headspace and Linear:
- Pure inline SVG vector illustration with native SMIL & CSS keyframe animations
  (floating celestial sun character, twinkling sparkle stars, soft sunlight rays).
- Letterpress-style individual digit OTP cards and vibrant pill CTA buttons.
- Editorial-grade typography with generous whitespace and zero robotic AI feel.
- Bulletproof HTML table layout tested across Gmail, Apple Mail, Outlook, and mobile clients.
"""

from app.core.config import settings

_SOCIAL_LINKS = {
    "facebook": "https://facebook.com/divinlink",
    "instagram": "https://instagram.com/divinlink",
    "twitter": "https://twitter.com/divinlink",
    "youtube": "https://youtube.com/@divinlink",
}

# 4 Minimalist monochrome social icons matching the Headspace screenshot
_SOCIAL_ICONS_ROW = f"""
<table role="presentation" cellpadding="0" cellspacing="0" border="0" style="margin:0 auto 22px;">
  <tr>
    <td style="padding:0 10px;">
      <a href="{_SOCIAL_LINKS['facebook']}" target="_blank" style="text-decoration:none;display:inline-block;color:#374151;">
        <svg width="20" height="20" viewBox="0 0 24 24" fill="currentColor">
          <path d="M24 12.073c0-6.627-5.373-12-12-12s-12 5.373-12 12c0 5.99 4.388 10.954 10.125 11.854v-8.385H7.078v-3.47h3.047V9.43c0-3.007 1.792-4.669 4.533-4.669 1.312 0 2.686.235 2.686.235v2.953H15.83c-1.491 0-1.956.925-1.956 1.874v2.25h3.328l-.532 3.47h-2.796v8.385C19.612 23.027 24 18.062 24 12.073z"/>
        </svg>
      </a>
    </td>
    <td style="padding:0 10px;">
      <a href="{_SOCIAL_LINKS['instagram']}" target="_blank" style="text-decoration:none;display:inline-block;color:#374151;">
        <svg width="20" height="20" viewBox="0 0 24 24" fill="currentColor">
          <path d="M12 2.163c3.204 0 3.584.012 4.85.07 3.252.148 4.771 1.691 4.919 4.919.058 1.265.069 1.645.069 4.849 0 3.205-.012 3.584-.069 4.849-.149 3.225-1.664 4.771-4.919 4.919-1.266.058-1.644.07-4.85.07-3.204 0-3.584-.012-4.849-.07-3.26-.149-4.771-1.699-4.919-4.92-.058-1.265-.07-1.644-.07-4.849 0-3.204.013-3.583.07-4.849.149-3.227 1.664-4.771 4.919-4.919 1.266-.057 1.645-.069 4.849-.069zm0-2.163c-3.259 0-3.667.014-4.947.072-4.358.2-6.78 2.618-6.98 6.98-.059 1.281-.073 1.689-.073 4.948 0 3.259.014 3.668.072 4.948.2 4.358 2.618 6.78 6.98 6.98 1.281.058 1.689.072 4.948.072 3.259 0 3.668-.014 4.948-.072 4.354-.2 6.782-2.618 6.979-6.98.059-1.28.073-1.689.073-4.948 0-3.259-.014-3.667-.072-4.947-.196-4.354-2.617-6.78-6.979-6.98-1.281-.059-1.69-.073-4.949-.073zm0 5.838c-3.403 0-6.162 2.759-6.162 6.162s2.759 6.163 6.162 6.163 6.162-2.759 6.162-6.163c0-3.403-2.759-6.162-6.162-6.162zm0 10.162c-2.209 0-4-1.79-4-4 0-2.209 1.791-4 4-4s4 1.791 4 4c0 2.21-1.791 4-4 4zm6.406-11.845c-.796 0-1.441.645-1.441 1.44s.645 1.44 1.441 1.44c.795 0 1.439-.645 1.439-1.44s-.644-1.44-1.439-1.44z"/>
        </svg>
      </a>
    </td>
    <td style="padding:0 10px;">
      <a href="{_SOCIAL_LINKS['twitter']}" target="_blank" style="text-decoration:none;display:inline-block;color:#374151;">
        <svg width="20" height="20" viewBox="0 0 24 24" fill="currentColor">
          <path d="M18.244 2.25h3.308l-7.227 8.26 8.502 11.24H16.17l-5.214-6.817L4.99 21.75H1.68l7.73-8.835L1.254 2.25H8.08l4.713 6.231zm-1.161 17.52h1.833L7.084 4.126H5.117z"/>
        </svg>
      </a>
    </td>
    <td style="padding:0 10px;">
      <a href="{_SOCIAL_LINKS['youtube']}" target="_blank" style="text-decoration:none;display:inline-block;color:#374151;">
        <svg width="20" height="20" viewBox="0 0 24 24" fill="currentColor">
          <path d="M23.498 6.186a3.016 3.016 0 0 0-2.122-2.136C19.505 3.545 12 3.545 12 3.545s-7.505 0-9.377.505A3.017 3.017 0 0 0 .502 6.186C0 8.07 0 12 0 12s0 3.93.502 5.814a3.016 3.016 0 0 0 2.122 2.136c1.871.505 9.376.505 9.376.505s7.505 0 9.377-.505a3.015 3.015 0 0 0 2.122-2.136C24 15.93 24 12 24 12s0-3.93-.502-5.814zM9.545 15.568V8.432L15.818 12l-6.273 3.568z"/>
        </svg>
      </a>
    </td>
  </tr>
</table>
"""


def _animated_hero_illustration_svg() -> str:
    """Returns an inline, animated SVG vector illustration matching the Headspace screenshot.

    Features:
    - Sunny yellow canvas with soft curved corners.
    - Arched sunlight beam sweeping from the left with glowing breathing opacity.
    - Creamy gentle rolling horizon hill.
    - Serene meditating sun character with closed smiling eyes that gently floats up and down.
    - Sparkling 4-point star that pulses and twinkles in real-time.
    - Embedded SMIL animations and CSS animations ensure it moves in Apple Mail & modern web clients,
      while rendering as a crisp, static illustration in Outlook.
    """
    return """
<svg width="340" height="180" viewBox="0 0 340 180" fill="none" xmlns="http://www.w3.org/2000/svg" style="width:100%;max-width:340px;height:auto;border-radius:22px;display:block;margin:0 auto;box-shadow:0 8px 24px -6px rgba(255,160,0,0.25);">
  <defs>
    <!-- Background Sunny Gradient -->
    <linearGradient id="headspaceSky" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#FFD12A"/>
      <stop offset="60%" stop-color="#FFBD14"/>
      <stop offset="100%" stop-color="#FFA800"/>
    </linearGradient>

    <!-- Sunbeam Gradient Arc -->
    <linearGradient id="headspaceBeam" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#FFF37A" stop-opacity="0.9"/>
      <stop offset="50%" stop-color="#FFE84D" stop-opacity="0.45"/>
      <stop offset="100%" stop-color="#FFD700" stop-opacity="0"/>
    </linearGradient>

    <!-- Character Radiant Gradient -->
    <linearGradient id="characterGrad" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#FF7600"/>
      <stop offset="100%" stop-color="#FF4D00"/>
    </linearGradient>
  </defs>

  <!-- 1. Rounded Sunny Yellow Canvas -->
  <rect width="340" height="180" rx="22" fill="url(#headspaceSky)"/>

  <!-- 2. Arched Sunlight Beam (matching the Headspace screenshot ray arc) -->
  <path d="M-10 35 C100 20, 220 65, 350 150 L350 180 L-10 180 Z" fill="url(#headspaceBeam)">
    <animate attributeName="opacity" values="0.7;0.95;0.7" dur="4s" repeatCount="indefinite"/>
  </path>

  <!-- 3. Gentle Rolling White Horizon Hill -->
  <path d="M-15 180 C65 110, 275 110, 355 180 Z" fill="#FFFFFF"/>

  <!-- 4. Peaceful Meditating Sun Character with Smooth Floating Motion -->
  <g class="celestial-float">
    <!-- Native SVG SMIL floating animation -->
    <animateTransform attributeName="transform" type="translate" values="0,0; 0,-6; 0,0" dur="3.6s" repeatCount="indefinite" additive="sum"/>

    <!-- Orange Character Body with soft drop shadow -->
    <circle cx="218" cy="94" r="41" fill="url(#characterGrad)" style="filter:drop-shadow(0 4px 10px rgba(255,80,0,0.3));"/>

    <!-- Subtle Soft Blush on Cheeks -->
    <circle cx="199" cy="99" r="4.5" fill="#FF8C38" opacity="0.55"/>
    <circle cx="237" cy="99" r="4.5" fill="#FF8C38" opacity="0.55"/>

    <!-- Signature Headspace Curved Smiling Eyes -->
    <path d="M201 92 C201 87, 211 87, 211 92" stroke="#421400" stroke-width="2.8" stroke-linecap="round" fill="none"/>
    <path d="M225 92 C225 87, 235 87, 235 92" stroke="#421400" stroke-width="2.8" stroke-linecap="round" fill="none"/>

    <!-- Gentle Serene Smile Line -->
    <path d="M214 101 C214 105, 222 105, 222 101" stroke="#421400" stroke-width="2.4" stroke-linecap="round" fill="none"/>

    <!-- Subtle Forehead Sparkle Dot -->
    <circle cx="218" cy="81" r="2" fill="#FFEAA0"/>
  </g>

  <!-- 5. Big Radiant 4-Point Sparkle Star (Twinkling & Breathing) -->
  <g transform="translate(156, 72)" class="star-twinkle">
    <!-- SVG SMIL scale animation -->
    <animateTransform attributeName="transform" type="scale" values="1;1.22;1" dur="2.6s" repeatCount="indefinite" transform-origin="156 72" additive="sum"/>
    <path d="M0 -17 C0 -7, -7 0, -17 0 C-7 0, 0 7, 0 17 C0 7, 7 0, 17 0 C7 0, 0 -7, 0 -17 Z" fill="#FFFFFF">
      <animate attributeName="opacity" values="0.8;1;0.8" dur="2.6s" repeatCount="indefinite"/>
    </path>
  </g>

  <!-- 6. Secondary Starlet (Near Character) -->
  <g transform="translate(178, 98)">
    <path d="M0 -8 C0 -3.5, -3.5 0, -8 0 C-3.5 0, 0 3.5, 0 8 C0 3.5, 3.5 0, 8 0 C3.5 0, 0 -3.5, 0 -8 Z" fill="#FFFFFF">
      <animate attributeName="opacity" values="0.45;0.95;0.45" dur="3s" repeatCount="indefinite"/>
    </path>
  </g>

  <!-- 7. Ambient Twinkling Cosmic Sparkles -->
  <circle cx="106" cy="46" r="2.5" fill="#FFFFFF">
    <animate attributeName="opacity" values="0.25;0.9;0.25" dur="2.2s" repeatCount="indefinite"/>
  </circle>
  <circle cx="272" cy="54" r="2.2" fill="#FFFFFF">
    <animate attributeName="opacity" values="0.3;0.95;0.3" dur="2.8s" repeatCount="indefinite"/>
  </circle>
  <circle cx="290" cy="100" r="1.8" fill="#FFFFFF">
    <animate attributeName="opacity" values="0.2;0.8;0.2" dur="3.4s" repeatCount="indefinite"/>
  </circle>
  <circle cx="74" cy="92" r="2" fill="#FFFFFF">
    <animate attributeName="opacity" values="0.3;0.85;0.3" dur="3.8s" repeatCount="indefinite"/>
  </circle>
</svg>
"""


def render_email(
    title: str,
    content_html: str,
    *,
    preheader: str = "",
    headline: str = "",
    lead_text: str = "",
) -> str:
    """Wraps body content in the ultra-aesthetic, Headspace-inspired layout."""
    hidden_preheader = (
        f'<div style="display:none;font-size:1px;color:#ffffff;line-height:1px;max-height:0px;max-width:0px;opacity:0;overflow:hidden;">{preheader}</div>'
        if preheader
        else ""
    )
    frontend_url = getattr(settings, "FRONTEND_URL", "https://astra-astrology-web.vercel.app")
    app_name = settings.APP_NAME or "DivinLink"
    support_email = settings.SUPPORT_EMAIL or "support@divinlink.com"

    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <meta name="color-scheme" content="light" />
  <meta name="supported-color-schemes" content="light" />
  <title>{title}</title>
  <style type="text/css">
    @keyframes floatCelestial {{
      0% {{ transform: translateY(0px); }}
      50% {{ transform: translateY(-6px); }}
      100% {{ transform: translateY(0px); }}
    }}
    @keyframes pulseSparkle {{
      0% {{ opacity: 0.75; transform: scale(1); }}
      50% {{ opacity: 1; transform: scale(1.15); }}
      100% {{ opacity: 0.75; transform: scale(1); }}
    }}
    @keyframes ctaHover {{
      0% {{ box-shadow: 0 6px 18px rgba(255,107,0,0.35); }}
      50% {{ box-shadow: 0 10px 24px rgba(255,107,0,0.48); }}
      100% {{ box-shadow: 0 6px 18px rgba(255,107,0,0.35); }}
    }}
    .celestial-float {{
      animation: floatCelestial 3.6s ease-in-out infinite;
    }}
    .star-twinkle {{
      animation: pulseSparkle 2.6s ease-in-out infinite;
    }}
    .cta-button:hover {{
      background: linear-gradient(135deg, #FF851A 0%, #FF4500 100%) !important;
      transform: translateY(-1px);
    }}
    .digit-box:hover {{
      border-color: #EA580C !important;
      background-color: #FFF3E6 !important;
    }}
  </style>
  <!--[if mso]>
  <style type="text/css">
    body, table, td, p, a, span {{ font-family: -apple-system, BlinkMacSystemFont, Arial, sans-serif !important; }}
  </style>
  <![endif]-->
</head>
<body style="margin:0;padding:0;background-color:#FAF8F5;font-family:-apple-system,BlinkMacSystemFont,'Plus Jakarta Sans','Inter',Roboto,'Helvetica Neue',Arial,sans-serif;-webkit-font-smoothing:antialiased;-moz-osx-font-smoothing:grayscale;">
  {hidden_preheader}

  <!-- Main Viewport Table -->
  <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="background-color:#FAF8F5;min-height:100vh;">
    <tr>
      <td align="center" style="padding:28px 14px 56px;">

        <!-- Outer Card (Max Width 520px matching Headspace proportions) -->
        <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="max-width:520px;background:#ffffff;border-radius:28px;overflow:hidden;box-shadow:0 8px 32px rgba(26,18,8,0.04);border:1px solid #F3EFEA;">

          <!-- 1. Header with Headspace-styled Brand Logo -->
          <tr>
            <td align="center" style="padding:36px 32px 24px;">
              <a href="{frontend_url}" target="_blank" style="text-decoration:none;display:inline-block;">
                <table role="presentation" cellpadding="0" cellspacing="0" border="0">
                  <tr>
                    <td style="vertical-align:middle;padding-right:9px;">
                      <!-- Warm Orange Sun Circle (Matching Headspace Icon Style) -->
                      <div style="width:34px;height:34px;border-radius:50%;background:#FF6B00;background:linear-gradient(135deg,#FF7A00 0%,#FF5000 100%);text-align:center;line-height:34px;color:#ffffff;font-size:16px;box-shadow:0 3px 10px rgba(255,107,0,0.35);">
                        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" style="vertical-align:middle;display:inline-block;">
                          <circle cx="12" cy="12" r="4.5" fill="#FFFFFF"/>
                          <path d="M12 2V5M12 19V22M2 12H5M19 12H22M4.93 4.93L7.05 7.05M16.95 16.95L19.07 19.07M4.93 19.07L7.05 16.95M16.95 7.05L19.07 4.93" stroke="#FFFFFF" stroke-width="2" stroke-linecap="round"/>
                        </svg>
                      </div>
                    </td>
                    <td style="vertical-align:middle;">
                      <span style="font-size:23px;font-weight:800;color:#18181B;letter-spacing:-0.5px;font-family:-apple-system,BlinkMacSystemFont,'Plus Jakarta Sans','Inter',sans-serif;">
                        {app_name.lower()}
                      </span>
                    </td>
                  </tr>
                </table>
              </a>
            </td>
          </tr>

          <!-- 2. Hero Vector Illustration (Warm Sunny Arched Art with Floating Sun) -->
          <tr>
            <td align="center" style="padding:0 32px;">
              {_animated_hero_illustration_svg()}
            </td>
          </tr>

          <!-- 3. Headline & Human-Crafted Lead Copy -->
          <tr>
            <td align="center" style="padding:28px 36px 0;">
              {f'<h1 style="margin:0 0 14px;font-size:31px;font-weight:800;color:#111827;line-height:1.25;letter-spacing:-0.7px;text-align:center;font-family:-apple-system,BlinkMacSystemFont,\'Plus Jakarta Sans\',sans-serif;">{headline}</h1>' if headline else ''}
              {f'<p style="margin:0 auto 26px;font-size:15px;line-height:1.68;color:#4B5563;text-align:center;max-width:430px;font-weight:400;">{lead_text}</p>' if lead_text else ''}
            </td>
          </tr>

          <!-- 4. Action Section (Tiles / Pill Button) -->
          <tr>
            <td align="center" style="padding:0 36px 36px;">
              {content_html}

              <!-- Support Text Box (Matching Headspace Screenshot Wording) -->
              <p style="margin:36px auto 0;font-size:13px;line-height:1.65;color:#6B7280;text-align:center;max-width:420px;font-weight:400;">
                If you have any questions, please visit our
                <a href="{frontend_url}" target="_blank" style="color:#EA580C;font-weight:700;text-decoration:none;">FAQs</a>
                or email us at
                <a href="mailto:{support_email}" style="color:#EA580C;font-weight:700;text-decoration:none;">{support_email}</a>.
                Our team can answer questions about your account or help you with your Vedic astrology practice.
              </p>

              <!-- Subtle Divider -->
              <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="margin:32px 0 22px;">
                <tr>
                  <td align="center">
                    <div style="width:56px;height:1px;background-color:#E5E7EB;"></div>
                  </td>
                </tr>
              </table>

              <!-- Minimalist Social Icons -->
              {_SOCIAL_ICONS_ROW}

              <!-- Footer Sub-Navigation Links -->
              <p style="margin:0 0 14px;font-size:12px;font-weight:500;color:#6B7280;text-align:center;letter-spacing:0.2px;">
                <a href="{frontend_url}/account" target="_blank" style="color:#6B7280;text-decoration:none;">My {app_name}</a>
                &nbsp;&nbsp;|&nbsp;&nbsp;
                <a href="{frontend_url}" target="_blank" style="color:#6B7280;text-decoration:none;">How it works</a>
                &nbsp;&nbsp;|&nbsp;&nbsp;
                <a href="{frontend_url}" target="_blank" style="color:#6B7280;text-decoration:none;">FAQs</a>
                &nbsp;&nbsp;|&nbsp;&nbsp;
                <a href="{frontend_url}" target="_blank" style="color:#6B7280;text-decoration:none;">T&amp;Cs</a>
                &nbsp;&nbsp;|&nbsp;&nbsp;
                <a href="{frontend_url}" target="_blank" style="color:#6B7280;text-decoration:none;">Privacy Policy</a>
              </p>

              <!-- Legal / Brand Note -->
              <p style="margin:0;font-size:11px;line-height:1.65;color:#9CA3AF;text-align:center;">
                You have received this email as a registered user of {app_name}&reg;<br />
                {app_name}, Inc. &bull; Authentic Vedic Wisdom &amp; Ephemeris Calculations<br />
                &copy; 2026 {app_name}. All rights reserved.
              </p>
            </td>
          </tr>

        </table>
        <!-- End Outer Card -->

      </td>
    </tr>
  </table>
</body>
</html>"""


def otp_email_html(code: str, purpose: str, name: str | None = None) -> str:
    """Renders the aesthetic OTP verification email with letterpress digit cards and pill button."""
    frontend_url = getattr(settings, "FRONTEND_URL", "https://astra-astrology-web.vercel.app")
    app_name = settings.APP_NAME or "DivinLink"

    headlines = {
        "signup": "Verify your email address",
        "login": "Sign in to DivinLink",
        "email_verification": "Verify your email address",
        "password_reset": "Reset your password",
    }
    headline = headlines.get(purpose, "Verify your email address")

    lead_copies = {
        "signup": (
            f"You’re so close to starting your {app_name} journey. To finish signing up, "
            f"just click the button below or enter the verification code. "
            f"The link will be valid for the next {settings.OTP_EXPIRE_MINUTES} minutes."
        ),
        "login": (
            f"Welcome back! Enter the verification code below to securely sign in to your "
            f"{app_name} account. The code will be valid for the next {settings.OTP_EXPIRE_MINUTES} minutes."
        ),
        "email_verification": (
            f"Please verify your email address to keep your {app_name} account secure. "
            f"Use the verification code below or click the button to continue."
        ),
        "password_reset": (
            f"We received a request to reset your {app_name} password. "
            f"Use the verification code below to choose a new password."
        ),
    }
    lead_text = lead_copies.get(
        purpose,
        f"You’re so close to starting your {app_name} journey. Use the code below to continue.",
    )

    action_button_label = "Verify my email" if purpose in ("signup", "email_verification") else "Continue to DivinLink"
    action_url = f"{frontend_url}/login" if purpose == "login" else f"{frontend_url}/register"

    # Split 6-digit code into individual letterpress cards for maximum bespoke feel
    digits = [c for c in code.strip() if c.isalnum()][:6]
    while len(digits) < 6:
        digits.append(" ")

    digit_cards_html = "".join(
        f"""
        <td style="padding:0 4px;">
          <div class="digit-box" style="width:42px;height:54px;line-height:54px;text-align:center;background:#FFF9F2;border:1.5px solid #FDBA74;border-radius:12px;font-size:26px;font-weight:800;color:#C2410C;font-family:ui-monospace,SFMono-Regular,Menlo,Monaco,Consolas,monospace;box-shadow:0 2px 6px rgba(234,88,12,0.06);transition:all .2s ease;">
            {d}
          </div>
        </td>
        """
        for d in digits
    )

    content = f"""
      <!-- Bespoke 6-Digit Letterpress Cards -->
      <table role="presentation" cellpadding="0" cellspacing="0" border="0" style="margin:0 auto 22px;">
        <tr>
          {digit_cards_html}
        </tr>
      </table>

      <!-- Headspace-Style Vibrant Rounded Pill Button -->
      <table role="presentation" cellpadding="0" cellspacing="0" border="0" style="margin:0 auto 16px;">
        <tr>
          <td align="center">
            <a href="{action_url}" target="_blank" class="cta-button" style="display:inline-block;background:#FF6B00;background:linear-gradient(135deg,#FF7A00 0%,#FF5500 100%);color:#ffffff;font-size:16px;font-weight:700;padding:16px 44px;border-radius:9999px;text-decoration:none;text-align:center;box-shadow:0 6px 20px rgba(255,107,0,0.38);letter-spacing:-0.2px;">
              {action_button_label}
            </a>
          </td>
        </tr>
      </table>

      <!-- Expiry Notice -->
      <p style="margin:0 auto;font-size:12.5px;color:#9CA3AF;text-align:center;font-weight:500;">
        The code will be valid for the next {settings.OTP_EXPIRE_MINUTES} minutes.
      </p>
    """

    return render_email(
        title=headline,
        content_html=content,
        preheader=f"{code} is your {app_name} verification code",
        headline=headline,
        lead_text=lead_text,
    )


def welcome_email_html(name: str | None = None) -> str:
    """Welcome onboarding email introducing the user to DivinLink with visual feature cards."""
    frontend_url = getattr(settings, "FRONTEND_URL", "https://astra-astrology-web.vercel.app")
    app_name = settings.APP_NAME or "DivinLink"
    greeting_name = f", {name}" if name else ""

    headline = f"Welcome to {app_name}{greeting_name}!"
    lead_text = (
        f"You’re officially part of the {app_name} family. Discover authentic Vedic astrology, "
        f"NASA JPL ephemeris precision charts, and daily spiritual guidance curated for your journey."
    )

    content = f"""
      <!-- Lifestyle Feature Cards -->
      <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="margin:0 0 24px;">
        <tr>
          <td style="padding:15px 18px;background:#FFFBF5;border:1px solid #FED7AA;border-radius:16px;text-align:left;">
            <p style="margin:0 0 4px;font-size:14px;font-weight:700;color:#9A3412;">
              &#10022; Authentic Vedic Kundli &amp; Dasha
            </p>
            <p style="margin:0;font-size:13px;line-height:1.55;color:#4B5563;">
              Full birth chart, planetary degrees, divisional charts and Vimshottari Mahadasha predictions.
            </p>
          </td>
        </tr>
        <tr><td style="height:10px;"></td></tr>
        <tr>
          <td style="padding:15px 18px;background:#FFFBF5;border:1px solid #FED7AA;border-radius:16px;text-align:left;">
            <p style="margin:0 0 4px;font-size:14px;font-weight:700;color:#9A3412;">
              &#10022; Numerology &amp; Lo Shu Grid
            </p>
            <p style="margin:0;font-size:13px;line-height:1.55;color:#4B5563;">
              Discover your Mulank, Bhagyank, lucky colors, business numerology and name correction.
            </p>
          </td>
        </tr>
        <tr><td style="height:10px;"></td></tr>
        <tr>
          <td style="padding:15px 18px;background:#FFFBF5;border:1px solid #FED7AA;border-radius:16px;text-align:left;">
            <p style="margin:0 0 4px;font-size:14px;font-weight:700;color:#9A3412;">
              &#10022; AI Astrologer &amp; Daily Panchang
            </p>
            <p style="margin:0;font-size:13px;line-height:1.55;color:#4B5563;">
              24/7 authentic Vedic AI consultation, auspicious Muhurat timings, and daily planetary hora.
            </p>
          </td>
        </tr>
      </table>

      <!-- Pill Button -->
      <table role="presentation" cellpadding="0" cellspacing="0" border="0" style="margin:0 auto 16px;">
        <tr>
          <td align="center">
            <a href="{frontend_url}" target="_blank" class="cta-button" style="display:inline-block;background:#FF6B00;background:linear-gradient(135deg,#FF7A00 0%,#FF5500 100%);color:#ffffff;font-size:16px;font-weight:700;padding:16px 44px;border-radius:9999px;text-decoration:none;text-align:center;box-shadow:0 6px 20px rgba(255,107,0,0.38);letter-spacing:-0.2px;">
              Explore your journey &rarr;
            </a>
          </td>
        </tr>
      </table>

      <p style="margin:0 auto;font-size:12.5px;color:#9CA3AF;text-align:center;font-weight:500;">
        Add your birth date, time, and location to generate your complete chart.
      </p>
    """

    return render_email(
        title=f"Welcome to {app_name}",
        content_html=content,
        preheader=f"Your {app_name} account is ready. Discover your personalized charts.",
        headline=headline,
        lead_text=lead_text,
    )


def astrologer_welcome_email_html(name: str, email: str, password: str) -> str:
    """Sent when an astrologer account is created with temporary credentials."""
    frontend_url = getattr(settings, "FRONTEND_URL", "https://astra-astrology-web.vercel.app")
    app_name = settings.APP_NAME or "DivinLink"

    headline = f"Welcome to {app_name}"
    lead_text = (
        f"Welcome, {name}! An astrologer account has been created for you on {app_name}. "
        f"Below are your temporary sign-in credentials to access the portal:"
    )

    content = f"""
      <!-- Credentials Card -->
      <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="margin:0 auto 24px;background:#FFF9F2;border:1.5px solid #FED7AA;border-radius:18px;">
        <tr>
          <td style="padding:22px 24px;text-align:left;">
            <p style="margin:0 0 4px;font-size:11px;font-weight:700;color:#9A3412;text-transform:uppercase;letter-spacing:1px;">
              Email Address
            </p>
            <p style="margin:0 0 16px;font-size:15px;font-weight:600;color:#1F2937;">
              {email}
            </p>
            <p style="margin:0 0 4px;font-size:11px;font-weight:700;color:#9A3412;text-transform:uppercase;letter-spacing:1px;">
              Temporary Password
            </p>
            <p style="margin:0;font-size:22px;font-weight:800;letter-spacing:2px;color:#C2410C;font-family:ui-monospace,SFMono-Regular,Menlo,Monaco,Consolas,monospace;">
              {password}
            </p>
          </td>
        </tr>
      </table>

      <!-- Pill Button -->
      <table role="presentation" cellpadding="0" cellspacing="0" border="0" style="margin:0 auto 16px;">
        <tr>
          <td align="center">
            <a href="{frontend_url}/login" target="_blank" class="cta-button" style="display:inline-block;background:#FF6B00;background:linear-gradient(135deg,#FF7A00 0%,#FF5500 100%);color:#ffffff;font-size:16px;font-weight:700;padding:16px 44px;border-radius:9999px;text-decoration:none;text-align:center;box-shadow:0 6px 20px rgba(255,107,0,0.38);letter-spacing:-0.2px;">
              Sign in to Astrologer Portal &rarr;
            </a>
          </td>
        </tr>
      </table>

      <p style="margin:0 auto;font-size:12px;color:#9A3412;background:#FEF3C7;padding:8px 14px;border-radius:8px;display:inline-block;text-align:center;">
        &#9888; <strong>Security notice:</strong> Please change this password immediately after your first sign-in.
      </p>
    """

    return render_email(
        title=f"Your {app_name} astrologer account",
        content_html=content,
        preheader=f"Welcome to {app_name}, {name}. Here are your credentials.",
        headline=headline,
        lead_text=lead_text,
    )


def purohit_welcome_email_html(name: str, email: str, password: str) -> str:
    """Sent when a Purohit (Vedic Priest) account is created with temporary credentials."""
    login_url = "https://admin.divinlink.com/login"
    app_name = settings.APP_NAME or "DivinLink"

    headline = f"পবিত্র DivinLink পুরোহিত পোর্টালে স্বাগতম"
    lead_text = (
        f"নমস্কার {name}! DivinLink বৈদিক ই-পূজা প্ল্যাটফর্মে আপনার পুরোহিত অ্যাকাউন্ট তৈরি সম্পন্ন হয়েছে। "
        f"নিচে আপনার লগইন তথ্য দেওয়া হলো। এই তথ্য দিয়ে আপনি পুরোহিত ড্যাশবোর্ডে প্রবেশ করে আপনার পূজার রেট ও উপস্থিতি নিয়ন্ত্রণ করতে পারবেন:"
    )

    content = f"""
      <!-- Credentials Card -->
      <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="margin:0 auto 24px;background:#FFF9F2;border:1.5px solid #FED7AA;border-radius:18px;">
        <tr>
          <td style="padding:22px 24px;text-align:left;">
            <p style="margin:0 0 4px;font-size:11px;font-weight:700;color:#9A3412;text-transform:uppercase;letter-spacing:1px;">
              Email / ইউজারনেম
            </p>
            <p style="margin:0 0 16px;font-size:15px;font-weight:600;color:#1F2937;">
              {email}
            </p>
            <p style="margin:0 0 4px;font-size:11px;font-weight:700;color:#9A3412;text-transform:uppercase;letter-spacing:1px;">
              Temporary Password / পাসওয়ার্ড
            </p>
            <p style="margin:0;font-size:22px;font-weight:800;letter-spacing:2px;color:#C2410C;font-family:ui-monospace,SFMono-Regular,Menlo,Monaco,Consolas,monospace;">
              {password}
            </p>
          </td>
        </tr>
      </table>

      <!-- Pill Button -->
      <table role="presentation" cellpadding="0" cellspacing="0" border="0" style="margin:0 auto 16px;">
        <tr>
          <td align="center">
            <a href="{login_url}" target="_blank" class="cta-button" style="display:inline-block;background:#B45309;background:linear-gradient(135deg,#D97706 0%,#B45309 100%);color:#ffffff;font-size:16px;font-weight:700;padding:16px 44px;border-radius:9999px;text-decoration:none;text-align:center;box-shadow:0 6px 20px rgba(180,83,9,0.38);letter-spacing:-0.2px;">
              পুরোহিত পোর্টালে লগইন করুন &rarr;
            </a>
          </td>
        </tr>
      </table>

      <p style="margin:0 auto;font-size:12px;color:#9A3412;background:#FEF3C7;padding:8px 14px;border-radius:8px;display:inline-block;text-align:center;">
        &#9888; <strong>নিরাপত্তা বার্তা:</strong> প্রথমবার লগইন করার পরেই সিকিউরিটি সেটিংস থেকে আপনার পাসওয়ার্ড পরিবর্তন করে নিন।
      </p>
    """

    return render_email(
        title=f"Welcome to {app_name} Purohit Portal",
        content_html=content,
        preheader=f"Welcome to {app_name} Purohit Portal, {name}. Your credentials are ready.",
        headline=headline,
        lead_text=lead_text,
    )


def generate_google_calendar_url(
    title: str,
    description: str,
    starts_at,
    ends_at,
    location: str = "",
) -> str:
    """Generates a 1-click Google Calendar add link."""
    import urllib.parse

    fmt = "%Y%m%dT%H%M%SZ"
    dates = f"{starts_at.strftime(fmt)}/{ends_at.strftime(fmt)}"
    params = {
        "action": "TEMPLATE",
        "text": title,
        "details": description,
        "dates": dates,
        "location": location,
    }
    return f"https://calendar.google.com/calendar/render?{urllib.parse.urlencode(params)}"


def appointment_reminder_client_email_html(
    *,
    client_name: str,
    astrologer_name: str,
    consultation_pillar: str,
    starts_at_str: str,
    chamber_url: str,
    calendar_url: str | None = None,
) -> str:
    """Aesthetic reminder email sent to the user/client 5 minutes before their session."""
    app_name = settings.APP_NAME or "DivinLink"

    headline = "Your consultation starts in 5 minutes! 🔔"
    lead_text = (
        f"Namaste {client_name}, your dedicated 1-on-1 sacred consultation with "
        f"<strong>{astrologer_name}</strong> is scheduled to begin in just 5 minutes."
    )

    pillar_clean = (consultation_pillar or "Vedic Astrology").replace("_", " ").title()

    cal_btn_html = ""
    if calendar_url:
        cal_btn_html = f"""
        <table role="presentation" cellpadding="0" cellspacing="0" border="0" style="margin:10px auto 0;">
          <tr>
            <td align="center">
              <a href="{calendar_url}" target="_blank" style="display:inline-block;color:#78350F;background:#FEF3C7;border:1px solid #FDE68A;font-size:12px;font-weight:700;padding:8px 18px;border-radius:9999px;text-decoration:none;">
                📅 Add to Google Calendar
              </a>
            </td>
          </tr>
        </table>
        """

    content = f"""
      <!-- Appointment Details Card -->
      <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="margin:0 auto 20px;background:#FFFDF7;border:1.5px solid #FCD34D;border-radius:20px;box-shadow:0 4px 16px rgba(217,119,6,0.08);">
        <tr>
          <td style="padding:22px 24px;text-align:left;">
            <p style="margin:0 0 4px;font-size:11px;font-weight:800;color:#B45309;text-transform:uppercase;letter-spacing:1px;">
              Vedic Specialist
            </p>
            <p style="margin:0 0 14px;font-size:18px;font-weight:700;color:#1E293B;">
              {astrologer_name}
            </p>

            <p style="margin:0 0 4px;font-size:11px;font-weight:800;color:#B45309;text-transform:uppercase;letter-spacing:1px;">
              Focus Pillar
            </p>
            <p style="margin:0 0 14px;font-size:15px;font-weight:600;color:#334155;">
              ✨ {pillar_clean}
            </p>

            <p style="margin:0 0 4px;font-size:11px;font-weight:800;color:#B45309;text-transform:uppercase;letter-spacing:1px;">
              Scheduled Timing (IST)
            </p>
            <p style="margin:0;font-size:16px;font-weight:700;color:#C2410C;">
              ⏰ {starts_at_str}
            </p>
          </td>
        </tr>
      </table>

      <!-- Primary Action CTA Button -->
      <table role="presentation" cellpadding="0" cellspacing="0" border="0" style="margin:0 auto 8px;">
        <tr>
          <td align="center">
            <a href="{chamber_url}" target="_blank" class="cta-button" style="display:inline-block;background:#D97706;background:linear-gradient(135deg,#F59E0B 0%,#D97706 100%);color:#ffffff;font-size:16px;font-weight:800;padding:16px 42px;border-radius:9999px;text-decoration:none;text-align:center;box-shadow:0 8px 24px rgba(217,119,6,0.35);letter-spacing:-0.2px;">
              ✨ Enter Consultation Chamber Now &rarr;
            </a>
          </td>
        </tr>
      </table>

      {cal_btn_html}

      <!-- Checklist Tip Card -->
      <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="margin:20px auto 0;background:#F8FAFC;border:1px solid #E2E8F0;border-radius:14px;">
        <tr>
          <td style="padding:14px 18px;text-align:left;font-size:12px;color:#475569;line-height:1.5;">
            💡 <strong>Quick Checklist:</strong> Please ensure you are in a quiet environment with a stable internet connection. If you have specific birth charts or queries prepared, have them ready.
          </td>
        </tr>
      </table>
    """

    return render_email(
        title=f"Consultation starts in 5 minutes — {app_name}",
        content_html=content,
        preheader=f"Your consultation with {astrologer_name} is starting in 5 minutes.",
        headline=headline,
        lead_text=lead_text,
    )


def appointment_reminder_astrologer_email_html(
    *,
    astrologer_name: str,
    client_name: str,
    consultation_pillar: str,
    birth_details_str: str | None = None,
    user_note: str | None = None,
    starts_at_str: str,
    admin_chamber_url: str,
    calendar_url: str | None = None,
) -> str:
    """Aesthetic reminder email sent to the Astrologer/Admin 5 minutes before the session."""
    app_name = settings.APP_NAME or "DivinLink"

    headline = "Incoming Client Session in 5 Minutes! 🔔"
    lead_text = (
        f"Namaste {astrologer_name}, client <strong>{client_name}</strong> is booked for a consultation "
        f"starting in 5 minutes. The consultation chamber is ready."
    )

    pillar_clean = (consultation_pillar or "Vedic Astrology").replace("_", " ").title()

    cal_btn_html = ""
    if calendar_url:
        cal_btn_html = f"""
        <table role="presentation" cellpadding="0" cellspacing="0" border="0" style="margin:10px auto 0;">
          <tr>
            <td align="center">
              <a href="{calendar_url}" target="_blank" style="display:inline-block;color:#0369A1;background:#E0F2FE;border:1px solid #BAE6FD;font-size:12px;font-weight:700;padding:8px 18px;border-radius:9999px;text-decoration:none;">
                📅 Add to Google Calendar
              </a>
            </td>
          </tr>
        </table>
        """

    birth_row = ""
    if birth_details_str:
        birth_row = f"""
            <p style="margin:0 0 4px;font-size:11px;font-weight:800;color:#0369A1;text-transform:uppercase;letter-spacing:1px;">
              Birth Details (Kundli)
            </p>
            <p style="margin:0 0 14px;font-size:13px;font-weight:600;color:#334155;">
              {birth_details_str}
            </p>
        """

    note_row = ""
    if user_note:
        note_row = f"""
            <p style="margin:0 0 4px;font-size:11px;font-weight:800;color:#0369A1;text-transform:uppercase;letter-spacing:1px;">
              Client Query / Notes
            </p>
            <p style="margin:0 0 14px;font-size:13px;font-weight:500;color:#475569;font-style:italic;">
              &ldquo;{user_note}&rdquo;
            </p>
        """

    content = f"""
      <!-- Client Session Details Card -->
      <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="margin:0 auto 20px;background:#F0F9FF;border:1.5px solid #BAE6FD;border-radius:20px;box-shadow:0 4px 16px rgba(3,105,161,0.08);">
        <tr>
          <td style="padding:22px 24px;text-align:left;">
            <p style="margin:0 0 4px;font-size:11px;font-weight:800;color:#0369A1;text-transform:uppercase;letter-spacing:1px;">
              Client Name
            </p>
            <p style="margin:0 0 14px;font-size:18px;font-weight:700;color:#0F172A;">
              {client_name}
            </p>

            <p style="margin:0 0 4px;font-size:11px;font-weight:800;color:#0369A1;text-transform:uppercase;letter-spacing:1px;">
              Topic / Pillar
            </p>
            <p style="margin:0 0 14px;font-size:15px;font-weight:600;color:#1E293B;">
              ✨ {pillar_clean}
            </p>

            {birth_row}
            {note_row}

            <p style="margin:0 0 4px;font-size:11px;font-weight:800;color:#0369A1;text-transform:uppercase;letter-spacing:1px;">
              Time (IST)
            </p>
            <p style="margin:0;font-size:16px;font-weight:700;color:#0284C7;">
              ⏰ {starts_at_str}
            </p>
          </td>
        </tr>
      </table>

      <!-- Primary Action CTA Button -->
      <table role="presentation" cellpadding="0" cellspacing="0" border="0" style="margin:0 auto 8px;">
        <tr>
          <td align="center">
            <a href="{admin_chamber_url}" target="_blank" class="cta-button" style="display:inline-block;background:#0284C7;background:linear-gradient(135deg,#0284C7 0%,#0369A1 100%);color:#ffffff;font-size:16px;font-weight:800;padding:16px 42px;border-radius:9999px;text-decoration:none;text-align:center;box-shadow:0 8px 24px rgba(2,132,199,0.35);letter-spacing:-0.2px;">
              🔮 Open Astrologer Chamber &rarr;
            </a>
          </td>
        </tr>
      </table>

      {cal_btn_html}
    """

    return render_email(
        title=f"Session alert: {client_name} in 5 minutes — {app_name}",
        content_html=content,
        preheader=f"Upcoming session with {client_name} starts in 5 minutes.",
        headline=headline,
        lead_text=lead_text,
    )


def appointment_rescheduled_client_email_html(
    *,
    client_name: str,
    astrologer_name: str,
    consultation_pillar: str,
    new_starts_at_str: str,
    chamber_url: str,
    reason: str | None = None,
    calendar_url: str | None = None,
) -> str:
    """Email sent to client when astrologer grants a courtesy reschedule."""
    app_name = settings.APP_NAME or "DivinLink"
    headline = "Your consultation has been rescheduled 🗓️"
    lead_text = (
        f"Namaste {client_name}, your consulting astrologer <strong>{astrologer_name}</strong> has granted a "
        f"courtesy reschedule for your sacred consultation."
    )
    pillar_clean = (consultation_pillar or "Vedic Astrology").replace("_", " ").title()

    reason_html = ""
    if reason:
        reason_html = f"""
        <p style="margin:0 0 4px;font-size:11px;font-weight:800;color:#B45309;text-transform:uppercase;letter-spacing:1px;">
          Reschedule Note
        </p>
        <p style="margin:0 0 14px;font-size:14px;color:#475569;font-style:italic;">
          “{reason}”
        </p>
        """

    cal_btn_html = ""
    if calendar_url:
        cal_btn_html = f"""
        <table role="presentation" cellpadding="0" cellspacing="0" border="0" style="margin:10px auto 0;">
          <tr>
            <td align="center">
              <a href="{calendar_url}" target="_blank" style="display:inline-block;color:#78350F;background:#FEF3C7;border:1px solid #FDE68A;font-size:12px;font-weight:700;padding:8px 18px;border-radius:9999px;text-decoration:none;">
                📅 Update Google Calendar
              </a>
            </td>
          </tr>
        </table>
        """

    content = f"""
      <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="margin:0 auto 20px;background:#FFFDF7;border:1.5px solid #FCD34D;border-radius:20px;box-shadow:0 4px 16px rgba(217,119,6,0.08);">
        <tr>
          <td style="padding:22px 24px;text-align:left;">
            <p style="margin:0 0 4px;font-size:11px;font-weight:800;color:#B45309;text-transform:uppercase;letter-spacing:1px;">
              Vedic Astrologer
            </p>
            <p style="margin:0 0 14px;font-size:18px;font-weight:700;color:#1E293B;">
              {astrologer_name}
            </p>

            <p style="margin:0 0 4px;font-size:11px;font-weight:800;color:#B45309;text-transform:uppercase;letter-spacing:1px;">
              Consultation Focus
            </p>
            <p style="margin:0 0 14px;font-size:15px;font-weight:600;color:#1E293B;">
              ✨ {pillar_clean}
            </p>

            {reason_html}

            <p style="margin:0 0 4px;font-size:11px;font-weight:800;color:#B45309;text-transform:uppercase;letter-spacing:1px;">
              New Scheduled Time (IST)
            </p>
            <p style="margin:0;font-size:17px;font-weight:800;color:#D97706;">
              ⏰ {new_starts_at_str}
            </p>
          </td>
        </tr>
      </table>

      <table role="presentation" cellpadding="0" cellspacing="0" border="0" style="margin:0 auto 8px;">
        <tr>
          <td align="center">
            <a href="{chamber_url}" target="_blank" class="cta-button" style="display:inline-block;background:#D97706;background:linear-gradient(135deg,#F59E0B 0%,#D97706 100%);color:#ffffff;font-size:16px;font-weight:800;padding:16px 42px;border-radius:9999px;text-decoration:none;text-align:center;box-shadow:0 8px 24px rgba(245,158,11,0.35);letter-spacing:-0.2px;">
              View My Appointments &rarr;
            </a>
          </td>
        </tr>
      </table>

      {cal_btn_html}
    """

    return render_email(
        title=f"Appointment Rescheduled: {astrologer_name} — {app_name}",
        content_html=content,
        preheader=f"Your session with {astrologer_name} has been moved to {new_starts_at_str}.",
        headline=headline,
        lead_text=lead_text,
    )


def appointment_no_show_client_email_html(
    *,
    client_name: str,
    astrologer_name: str,
    consultation_pillar: str,
    starts_at_str: str,
    support_url: str,
    wait_minutes: int = 15,
) -> str:
    """Email sent to client when marked as No-Show by the astrologer after waiting 10-15m."""
    app_name = settings.APP_NAME or "DivinLink"
    headline = "Missed Consultation Notice (No-Show) ⚠️"
    lead_text = (
        f"Namaste {client_name}, your consulting astrologer <strong>{astrologer_name}</strong> was present in the chamber "
        f"and waited for {wait_minutes} minutes, but you were unable to attend the scheduled session."
    )
    pillar_clean = (consultation_pillar or "Vedic Astrology").replace("_", " ").title()

    content = f"""
      <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="margin:0 auto 20px;background:#FFFBFB;border:1.5px solid #FCA5A5;border-radius:20px;box-shadow:0 4px 16px rgba(239,68,68,0.08);">
        <tr>
          <td style="padding:22px 24px;text-align:left;">
            <p style="margin:0 0 4px;font-size:11px;font-weight:800;color:#B91C1C;text-transform:uppercase;letter-spacing:1px;">
              Session Status
            </p>
            <p style="margin:0 0 14px;font-size:16px;font-weight:700;color:#991B1B;">
              Closed as Client No-Show
            </p>

            <p style="margin:0 0 4px;font-size:11px;font-weight:800;color:#475569;text-transform:uppercase;letter-spacing:1px;">
              Vedic Astrologer
            </p>
            <p style="margin:0 0 14px;font-size:15px;font-weight:600;color:#1E293B;">
              {astrologer_name} ({pillar_clean})
            </p>

            <p style="margin:0 0 4px;font-size:11px;font-weight:800;color:#475569;text-transform:uppercase;letter-spacing:1px;">
              Scheduled Timing
            </p>
            <p style="margin:0 0 14px;font-size:14px;font-weight:600;color:#1E293B;">
              {starts_at_str}
            </p>

            <p style="margin:0;font-size:12px;color:#64748B;line-height:1.5;">
              As per Astra consultation policy, the astrologer's reserved time is compensated and the session fee has been settled. If you experienced an emergency, please contact support.
            </p>
          </td>
        </tr>
      </table>

      <table role="presentation" cellpadding="0" cellspacing="0" border="0" style="margin:0 auto 8px;">
        <tr>
          <td align="center">
            <a href="{support_url}" target="_blank" class="cta-button" style="display:inline-block;background:#475569;color:#ffffff;font-size:15px;font-weight:700;padding:14px 36px;border-radius:9999px;text-decoration:none;text-align:center;">
              Contact Support
            </a>
          </td>
        </tr>
      </table>
    """

    return render_email(
        title=f"Missed Consultation Notice — {app_name}",
        content_html=content,
        preheader=f"Consultation with {astrologer_name} on {starts_at_str} marked as missed.",
        headline=headline,
        lead_text=lead_text,
    )


def appointment_brahma_pause_client_email_html(
    *,
    client_name: str,
    astrologer_name: str,
    consultation_pillar: str,
    scheduled_starts_at_str: str,
    pause_until_str: str,
    reason: str | None = None,
    appointments_url: str,
) -> str:
    """Email sent to seeker when an astrologer activates Brahma Pause affecting their booking."""
    app_name = settings.APP_NAME or "DivinLink"
    headline = "Important Notice: Panditji on Brahma Pause 🕊️"
    lead_text = (
        f"Namaste {client_name}, your consulting astrologer <strong>{astrologer_name}</strong> has activated a temporary "
        f"<strong>Brahma Pause (Emergency Break)</strong> until {pause_until_str} due to {reason or 'an unforeseen emergency'}. "
        f"Your booking and funds are 100% safe."
    )
    pillar_clean = (consultation_pillar or "Vedic Astrology").replace("_", " ").title()

    content = f"""
      <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="margin:0 auto 20px;background:#FAF5FF;border:1.5px solid #D8B4FE;border-radius:20px;box-shadow:0 4px 16px rgba(168,85,247,0.08);">
        <tr>
          <td style="padding:22px 24px;text-align:left;">
            <p style="margin:0 0 4px;font-size:11px;font-weight:800;color:#7E22CE;text-transform:uppercase;letter-spacing:1px;">
              Sacred Notice
            </p>
            <p style="margin:0 0 14px;font-size:16px;font-weight:700;color:#581C87;">
              Temporary Astrologer Pause Active
            </p>

            <p style="margin:0 0 4px;font-size:11px;font-weight:800;color:#475569;text-transform:uppercase;letter-spacing:1px;">
              Consulting Astrologer
            </p>
            <p style="margin:0 0 14px;font-size:15px;font-weight:600;color:#1E293B;">
              {astrologer_name} ({pillar_clean})
            </p>

            <p style="margin:0 0 4px;font-size:11px;font-weight:800;color:#475569;text-transform:uppercase;letter-spacing:1px;">
              Originally Scheduled For
            </p>
            <p style="margin:0 0 14px;font-size:14px;font-weight:600;color:#1E293B;">
              {scheduled_starts_at_str}
            </p>

            <p style="margin:0 0 4px;font-size:11px;font-weight:800;color:#7E22CE;text-transform:uppercase;letter-spacing:1px;">
              Expected Availability Return
            </p>
            <p style="margin:0 0 14px;font-size:14px;font-weight:700;color:#7E22CE;">
              After {pause_until_str}
            </p>

            <div style="background:#FFFFFF;border:1px solid #E9D5FF;border-radius:12px;padding:14px 16px;margin:16px 0 0;">
              <p style="margin:0 0 8px;font-size:13px;font-weight:700;color:#581C87;">
                Your Options (100% Free Choice):
              </p>
              <p style="margin:0 0 6px;font-size:12px;color:#475569;line-height:1.5;">
                • <strong>Option A (Complimentary Reschedule):</strong> Shift to tomorrow or pick any upcoming open slot at no extra charge.
              </p>
              <p style="margin:0;font-size:12px;color:#475569;line-height:1.5;">
                • <strong>Option B (100% Instant Refund):</strong> Cancel with one click and receive 100% of your deposit and held balance back to your wallet instantly.
              </p>
            </div>
          </td>
        </tr>
      </table>

      <table role="presentation" cellpadding="0" cellspacing="0" border="0" style="margin:0 auto 8px;">
        <tr>
          <td align="center">
            <a href="{appointments_url}" target="_blank" class="cta-button" style="display:inline-block;background:linear-gradient(135deg,#9333EA 0%,#7E22CE 100%);color:#ffffff;font-size:15px;font-weight:700;padding:14px 36px;border-radius:9999px;text-decoration:none;text-align:center;box-shadow:0 4px 14px rgba(147,51,234,0.35);">
              Choose Option in My Appointments
            </a>
          </td>
        </tr>
      </table>
    """

    return render_email(
        title=f"Brahma Pause Notice — {app_name}",
        content_html=content,
        preheader=f"{astrologer_name} is on temporary emergency break until {pause_until_str}.",
        headline=headline,
        lead_text=lead_text,
    )


def appointment_btr_requested_client_email_html(
    *,
    client_name: str,
    astrologer_name: str,
    scheduled_starts_at_str: str,
    astrologer_note: str | None = None,
    appointments_url: str,
) -> str:
    """Email sent to seeker when an astrologer requests Birth Time Rectification (BTR)."""
    app_name = settings.APP_NAME or "DivinLink"
    headline = "Birth Time Rectification Request ⏳"
    lead_text = (
        f"Namaste {client_name}, your consulting astrologer <strong>{astrologer_name}</strong> has requested verification "
        f"or precision correction of your birth time for the consultation on {scheduled_starts_at_str}."
    )

    content = f"""
      <table role="presentation" cellpadding="0" cellspacing="0" border="0" width="100%" style="background:#F0F9FF;border:1px solid #BAE6FD;border-radius:16px;padding:20px;margin-bottom:24px;">
        <tr>
          <td>
            <p style="margin:0 0 10px;font-size:14px;font-weight:700;color:#0369A1;">
              🧭 Why Precise Birth Time Matters in Vedic Astrology:
            </p>
            <p style="margin:0 0 10px;font-size:12px;color:#334155;line-height:1.6;">
              In Vedic Jyotish, ascendant cusps shift every few minutes. Subtle variations alter the D9 Navamsha and planetary sub-periods (Antardasha). Providing your exact hospital-recorded or family-verified birth time ensures mathematically precise astrological calculations.
            </p>
            {f'''
            <div style="background:#FFFFFF;border-left:4px solid #0284C7;border-radius:8px;padding:12px 14px;margin:12px 0 0;">
              <p style="margin:0 0 4px;font-size:11px;font-weight:700;color:#0284C7;text-transform:uppercase;">
                Note from {astrologer_name}:
              </p>
              <p style="margin:0;font-size:13px;color:#0F172A;font-style:italic;line-height:1.5;">
                "{astrologer_note}"
              </p>
            </div>
            ''' if astrologer_note else ''}
          </td>
        </tr>
      </table>

      <table role="presentation" cellpadding="0" cellspacing="0" border="0" style="margin:0 auto 12px;">
        <tr>
          <td align="center">
            <a href="{appointments_url}" target="_blank" class="cta-button" style="display:inline-block;background:linear-gradient(135deg,#0284C7 0%,#0369A1 100%);color:#ffffff;font-size:15px;font-weight:700;padding:14px 36px;border-radius:9999px;text-decoration:none;text-align:center;box-shadow:0 4px 14px rgba(2,132,199,0.35);">
              Update Exact Birth Time Now
            </a>
          </td>
        </tr>
      </table>
    """

    return render_email(
        title=f"Birth Time Rectification Request — {app_name}",
        content_html=content,
        preheader=f"{astrologer_name} requested birth time rectification for your session.",
        headline=headline,
        lead_text=lead_text,
    )


def appointment_btr_updated_astrologer_email_html(
    *,
    astrologer_name: str,
    client_name: str,
    scheduled_starts_at_str: str,
    birth_date: str,
    birth_time: str,
    birth_place: str,
    client_notes: str | None = None,
    dossier_url: str,
) -> str:
    """Email sent to astrologer when client fulfills BTR request with updated birth data."""
    app_name = settings.APP_NAME or "DivinLink"
    headline = "Client Updated Birth Details 🌟"
    lead_text = (
        f"Namaste {astrologer_name}, your seeker <strong>{client_name}</strong> has successfully submitted their "
        f"rectified birth details for the session on {scheduled_starts_at_str}."
    )

    content = f"""
      <table role="presentation" cellpadding="0" cellspacing="0" border="0" width="100%" style="background:#F0FDF4;border:1px solid #BBF7D0;border-radius:16px;padding:20px;margin-bottom:24px;">
        <tr>
          <td>
            <p style="margin:0 0 12px;font-size:14px;font-weight:700;color:#15803D;">
              📋 Rectified Birth Parameters:
            </p>
            <table role="presentation" cellpadding="0" cellspacing="0" border="0" width="100%" style="font-size:13px;color:#1E293B;">
              <tr>
                <td style="padding:4px 0;font-weight:600;width:120px;">Birth Date:</td>
                <td style="padding:4px 0;">{birth_date}</td>
              </tr>
              <tr>
                <td style="padding:4px 0;font-weight:600;">Exact Time:</td>
                <td style="padding:4px 0;font-weight:700;color:#16A34A;">{birth_time}</td>
              </tr>
              <tr>
                <td style="padding:4px 0;font-weight:600;">Birth Place:</td>
                <td style="padding:4px 0;">{birth_place}</td>
              </tr>
              {f'''
              <tr>
                <td style="padding:4px 0;font-weight:600;">Client Note:</td>
                <td style="padding:4px 0;font-style:italic;">{client_notes}</td>
              </tr>
              ''' if client_notes else ''}
            </table>
          </td>
        </tr>
      </table>

      <table role="presentation" cellpadding="0" cellspacing="0" border="0" style="margin:0 auto 12px;">
        <tr>
          <td align="center">
            <a href="{dossier_url}" target="_blank" class="cta-button" style="display:inline-block;background:linear-gradient(135deg,#16A34A 0%,#15803D 100%);color:#ffffff;font-size:15px;font-weight:700;padding:14px 36px;border-radius:9999px;text-decoration:none;text-align:center;box-shadow:0 4px 14px rgba(22,163,74,0.35);">
              Review Pre-Flight Dossier
            </a>
          </td>
        </tr>
      </table>
    """

    return render_email(
        title=f"Birth Details Rectified — {app_name}",
        content_html=content,
        preheader=f"{client_name} updated their exact birth time for the upcoming session.",
        headline=headline,
        lead_text=lead_text,
    )


def course_certificate_email_html(
    user_name: str,
    course_title: str,
    certificate_id: str,
    issued_date: str,
    verify_url: str,
    instructor_name: str = "Pt. Acharya Rahul Sharma",
) -> str:
    """Ultra-premium congratulatory email template for Gurukul masterclass graduation."""
    app_name = "DivinLink Gurukul"
    headline = "🎓 অভিনন্দন • DivinLink Gurukul Consecration Certificate"
    lead_text = (
        f"Dear <strong>{user_name}</strong>, with great pride and cosmic honor, the Acharyas and faculty "
        f"of DivinLink Gurukul solemnly confer upon you this <strong>Official Certificate of Scholarly Excellence</strong>."
    )

    content = f"""
      <table role="presentation" cellpadding="0" cellspacing="0" border="0" width="100%" style="margin:0 0 28px;background:linear-gradient(135deg,#FFFDF7 0%,#FDF6E2 100%);border:2px solid #C89B3C;border-radius:18px;overflow:hidden;box-shadow:0 6px 20px rgba(200,155,60,0.15);">
        <tr>
          <td style="padding:28px 24px;text-align:center;">
            <div style="font-size:32px;line-height:1;margin-bottom:8px;color:#8B6508;">ॐ</div>
            <div style="font-size:11px;font-weight:800;letter-spacing:2px;color:#8B6508;text-transform:uppercase;margin-bottom:6px;">
              DivinLink Gurukul • বিশ্ব জ্যোতিষ বিদ্যাপীঠ
            </div>
            <div style="font-size:18px;font-family:Georgia,serif;font-weight:700;color:#1F2937;margin-bottom:14px;">
              Certificate of Scholarly Excellence & Mastery
            </div>

            <div style="margin:16px auto;padding:12px;background:#FAF5E4;border:1px dashed #C89B3C;border-radius:12px;max-width:440px;">
              <div style="font-size:12px;color:#6B7280;margin-bottom:4px;text-transform:uppercase;letter-spacing:1px;">Conferred for Masterclass</div>
              <div style="font-size:16px;font-family:Georgia,serif;font-weight:700;color:#92400E;line-height:1.4;">
                {course_title}
              </div>
            </div>

            <table role="presentation" cellpadding="0" cellspacing="0" border="0" width="100%" style="margin:18px 0;font-size:13px;text-align:left;">
              <tr>
                <td style="padding:6px 12px;color:#6B7280;font-weight:600;width:40%;">Certificate ID:</td>
                <td style="padding:6px 12px;color:#1F2937;font-family:monospace;font-weight:700;">{certificate_id}</td>
              </tr>
              <tr>
                <td style="padding:6px 12px;color:#6B7280;font-weight:600;">Honor Distinction:</td>
                <td style="padding:6px 12px;color:#16A34A;font-weight:700;">Vidya Parangata (100% Mastery)</td>
              </tr>
              <tr>
                <td style="padding:6px 12px;color:#6B7280;font-weight:600;">Conferred By:</td>
                <td style="padding:6px 12px;color:#1F2937;font-weight:600;">{instructor_name}</td>
              </tr>
              <tr>
                <td style="padding:6px 12px;color:#6B7280;font-weight:600;">Date of Consecration:</td>
                <td style="padding:6px 12px;color:#1F2937;">{issued_date}</td>
              </tr>
            </table>

            <div style="padding:14px;background:#FFFFFF;border:1px solid #E5E7EB;border-radius:12px;margin-top:16px;font-size:12px;color:#4B5563;font-style:italic;">
              "विद्या ददाति विनयं विनयाद्याति पात्रताम् । पात्रत्वाद्धनमाप्नोति धनाद्धर्मं ततः सुखम् ॥"<br>
              <span style="font-size:11px;color:#9CA3AF;font-style:normal;">(Knowledge bestows humility, humility brings worthiness, and worthiness yields eternal peace).</span>
            </div>
          </td>
        </tr>
      </table>

      <table role="presentation" cellpadding="0" cellspacing="0" border="0" style="margin:0 auto 16px;">
        <tr>
          <td align="center">
            <a href="{verify_url}" target="_blank" class="cta-button" style="display:inline-block;background:linear-gradient(135deg,#D97706 0%,#B45309 100%);color:#ffffff;font-size:15px;font-weight:700;padding:15px 38px;border-radius:9999px;text-decoration:none;text-align:center;box-shadow:0 6px 18px rgba(217,119,6,0.35);">
              📜 View & Print Official Certificate
            </a>
          </td>
        </tr>
      </table>

      <div style="text-align:center;font-size:12px;color:#9CA3AF;margin-bottom:8px;">
        You can also verify and present this credential anytime via your public verification link:<br>
        <a href="{verify_url}" target="_blank" style="color:#B45309;font-weight:600;word-break:break-all;">{verify_url}</a>
      </div>
    """

    return render_email(
        title=f"Course Graduation Certificate — {course_title}",
        content_html=content,
        preheader=f"Congratulations {user_name}! Your Official Certificate for {course_title} is ready.",
        headline=headline,
        lead_text=lead_text,
    )


def shop_order_refund_email_html(
    order_number: str,
    amount_inr: float,
    upi_id: str | None = None,
    transaction_id: str | None = None,
    items_count: int = 1,
    recipient_name: str | None = None,
) -> str:
    """Dispatched when admin completes refund payout to customer's UPI account."""
    app_name = settings.APP_NAME or "DivinLink"
    orders_url = "https://www.divinlink.com/account/orders"
    formatted_amount = f"₹{amount_inr:,.2f}"
    name_greeting = f"নমস্কার {recipient_name}!" if recipient_name else "নমস্কার শ্রদ্ধেয় ভক্ত!"

    headline = f"অর্ডার #{order_number}-এর রিফান্ড সফলভাবে সম্পন্ন হয়েছে"
    lead_text = (
        f"{name_greeting} আপনার বাতিলকৃত অর্ডার <strong>#{order_number}</strong>-এর সম্পূর্ণ মূল্য "
        f"সরাসরি আপনার দেওয়া UPI অ্যাকাউন্টে সফলভাবে রিফান্ড করে দেওয়া হয়েছে।"
    )

    content = f"""
      <!-- Refund Receipt Box -->
      <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="margin:0 auto 24px;background:#F0FDF4;border:1.5px solid #BBF7D0;border-radius:18px;">
        <tr>
          <td style="padding:24px;text-align:left;">
            <div style="display:flex;align-items:center;margin-bottom:14px;">
              <span style="font-size:20px;margin-right:8px;">✅</span>
              <span style="font-size:16px;font-weight:800;color:#166534;letter-spacing:-0.2px;">
                রিফান্ড কনফার্মেশন রসিদ
              </span>
            </div>

            <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="font-size:13px;color:#374151;line-height:1.8;">
              <tr>
                <td style="padding:4px 0;color:#6B7280;width:45%;">অর্ডার নম্বর:</td>
                <td style="padding:4px 0;font-weight:700;color:#111827;">#{order_number}</td>
              </tr>
              <tr>
                <td style="padding:4px 0;color:#6B7280;">মোট রিফান্ড পরিমাণ:</td>
                <td style="padding:4px 0;font-weight:800;font-size:18px;color:#15803D;">{formatted_amount}</td>
              </tr>
              <tr>
                <td style="padding:4px 0;color:#6B7280;">প্রেরিত UPI ID:</td>
                <td style="padding:4px 0;font-weight:700;color:#111827;font-family:ui-monospace,monospace;">{upi_id or 'Provided UPI / QR Code'}</td>
              </tr>
              <tr>
                <td style="padding:4px 0;color:#6B7280;">ব্যাংক UTR / লেনদেন আইডি:</td>
                <td style="padding:4px 0;font-weight:700;color:#1E3A8A;font-family:ui-monospace,monospace;">{transaction_id or 'Verified by Admin'}</td>
              </tr>
              <tr>
                <td style="padding:4px 0;color:#6B7280;">আইটেম সংখ্যা:</td>
                <td style="padding:4px 0;font-weight:600;color:#111827;">{items_count} টি সামগ্রী</td>
              </tr>
            </table>
          </td>
        </tr>
      </table>

      <!-- CTA Button -->
      <table role="presentation" cellpadding="0" cellspacing="0" border="0" style="margin:0 auto 20px;">
        <tr>
          <td align="center">
            <a href="{orders_url}" target="_blank" class="cta-button" style="display:inline-block;background:linear-gradient(135deg,#15803D 0%,#166534 100%);color:#ffffff;font-size:15px;font-weight:700;padding:15px 42px;border-radius:9999px;text-decoration:none;text-align:center;box-shadow:0 6px 20px rgba(22,101,52,0.35);">
              📦 আপনার অর্ডার স্ট্যাটাস দেখুন &rarr;
            </a>
          </td>
        </tr>
      </table>

      <div style="text-align:center;font-size:12px;color:#6B7280;line-height:1.6;margin-top:16px;">
        আপনার ব্যাংকের নিয়ম অনুযায়ী টাকা পৌঁছাতে কিছু সময় লাগতে পারে।<br/>
        যেকোনো প্রয়োজনে আমাদের হেল্পলাইনে যোগাযোগ করুন: <a href="mailto:support@divinlink.com" style="color:#15803D;font-weight:600;">support@divinlink.com</a>
      </div>
    """

    return render_email(
        title=f"Refund Processed for Order #{order_number} — {app_name}",
        content_html=content,
        preheader=f"Your refund of {formatted_amount} for Order #{order_number} has been sent to your UPI.",
        headline=headline,
        lead_text=lead_text,
    )


def course_purchase_invoice_email_html(
    user_name: str,
    user_email: str,
    course_title: str,
    invoice_number: str,
    order_id: str,
    payment_id: str,
    amount_inr: float,
    payment_method: str = "Online / Razorpay",
    purchase_date: str = "",
    course_url: str = "",
    invoice_url: str = "",
    instructor_name: str = "Pt. Acharya Rahul Sharma",
    access_type: str = "Lifetime Access",
) -> str:
    """Official, luxury Tax Invoice & Enrollment Receipt email template for Gurukul course purchases."""
    app_name = "DivinLink Gurukul"
    headline = "🧾 Tax Invoice & Gurukul Enrollment Receipt"
    formatted_amount = f"₹{amount_inr:,.2f}".replace(".00", "")

    lead_text = (
        f"Dear <strong>{user_name}</strong>, thank you for embarking on your sacred learning journey. "
        f"Your payment of <strong>{formatted_amount}</strong> for <strong>{course_title}</strong> has been "
        f"successfully verified and your complete student curriculum is now officially consecrated and unlocked."
    )

    frontend_base = getattr(settings, "FRONTEND_URL", "https://astra-astrology-web.vercel.app").rstrip("/")
    if not course_url:
        course_url = f"{frontend_base}/account/courses"
    if not invoice_url:
        invoice_url = f"{frontend_base}/account/courses"

    content = f"""
      <!-- Official Invoice Card -->
      <table role="presentation" cellpadding="0" cellspacing="0" border="0" width="100%" style="margin:0 0 24px;background:#FFFFFF;border:2px solid #C89B3C;border-radius:18px;overflow:hidden;box-shadow:0 6px 24px rgba(200,155,60,0.15);">
        <!-- Top Golden Header Banner -->
        <tr>
          <td style="background:linear-gradient(135deg,#FFFDF7 0%,#FDF6E2 100%);padding:24px 20px;text-align:center;border-bottom:1px solid #E5D5A5;">
            <div style="font-size:30px;line-height:1;margin-bottom:6px;color:#8B6508;">ॐ</div>
            <div style="font-size:11px;font-weight:800;letter-spacing:2px;color:#8B6508;text-transform:uppercase;margin-bottom:4px;">
              DivinLink Gurukul • বিশ্ব জ্যোতিষ বিদ্যাপীঠ
            </div>
            <div style="font-size:17px;font-family:Georgia,serif;font-weight:700;color:#1F2937;">
              Official Tax Invoice &amp; Consecrated Enrollment Bill
            </div>
          </td>
        </tr>

        <!-- Invoice & Payment Metadata Grid -->
        <tr>
          <td style="padding:22px 24px;">
            <table role="presentation" cellpadding="0" cellspacing="0" border="0" width="100%" style="font-size:13px;border-bottom:1px solid #F1F5F9;padding-bottom:16px;">
              <tr>
                <td style="padding:5px 0;color:#64748B;font-weight:600;width:40%;">Invoice Number:</td>
                <td style="padding:5px 0;color:#0F172A;font-family:monospace;font-weight:700;">#{invoice_number}</td>
              </tr>
              <tr>
                <td style="padding:5px 0;color:#64748B;font-weight:600;">Date of Issuance:</td>
                <td style="padding:5px 0;color:#0F172A;">{purchase_date}</td>
              </tr>
              <tr>
                <td style="padding:5px 0;color:#64748B;font-weight:600;">Razorpay Payment ID:</td>
                <td style="padding:5px 0;color:#0F172A;font-family:monospace;font-weight:600;">{payment_id}</td>
              </tr>
              <tr>
                <td style="padding:5px 0;color:#64748B;font-weight:600;">Order Reference:</td>
                <td style="padding:5px 0;color:#0F172A;font-family:monospace;">{order_id}</td>
              </tr>
              <tr>
                <td style="padding:5px 0;color:#64748B;font-weight:600;">Payment Mode:</td>
                <td style="padding:5px 0;color:#0F172A;font-weight:600;">{payment_method}</td>
              </tr>
              <tr>
                <td style="padding:5px 0;color:#64748B;font-weight:600;">Payment Status:</td>
                <td style="padding:5px 0;">
                  <span style="display:inline-block;padding:2px 8px;background:#ECFDF5;color:#059669;border-radius:9999px;font-size:11px;font-weight:700;border:1px solid #A7F3D0;">
                    ✓ PAID &amp; CAPTURED
                  </span>
                </td>
              </tr>
            </table>

            <!-- Course Line Item Box -->
            <div style="margin:18px 0;padding:16px;background:#FAF8F5;border:1px solid #E2E8F0;border-radius:12px;">
              <div style="font-size:11px;font-weight:800;color:#8B6508;letter-spacing:1px;text-transform:uppercase;margin-bottom:6px;">
                ENROLLED GURUKUL MASTERCLASS
              </div>
              <div style="font-size:16px;font-family:Georgia,serif;font-weight:700;color:#0F172A;line-height:1.4;margin-bottom:6px;">
                {course_title}
              </div>
              <table role="presentation" cellpadding="0" cellspacing="0" border="0" width="100%" style="font-size:12px;color:#475569;margin-top:6px;">
                <tr>
                  <td style="padding:3px 0;">• Faculty / Master:</td>
                  <td style="padding:3px 0;text-align:right;font-weight:600;color:#1F2937;">{instructor_name}</td>
                </tr>
                <tr>
                  <td style="padding:3px 0;">• Course Access:</td>
                  <td style="padding:3px 0;text-align:right;font-weight:600;color:#059669;">{access_type}</td>
                </tr>
                <tr>
                  <td style="padding:3px 0;">• Service Classification (SAC):</td>
                  <td style="padding:3px 0;text-align:right;font-family:monospace;">999293 (Coaching/Training)</td>
                </tr>
                <tr>
                  <td style="padding:3px 0;">• Certification:</td>
                  <td style="padding:3px 0;text-align:right;font-weight:600;color:#D97706;">Official Gurukul Certificate Included</td>
                </tr>
              </table>
            </div>

            <!-- Grand Total Box -->
            <table role="presentation" cellpadding="0" cellspacing="0" border="0" width="100%" style="margin-top:12px;padding:12px 14px;background:#F8FAFC;border-radius:10px;">
              <tr>
                <td style="font-size:14px;font-weight:700;color:#0F172A;">Total Net Amount Paid:</td>
                <td style="font-size:18px;font-weight:800;color:#B45309;text-align:right;">{formatted_amount}</td>
              </tr>
            </table>
          </td>
        </tr>
      </table>

      <!-- Two Action Buttons (CTA) -->
      <table role="presentation" cellpadding="0" cellspacing="0" border="0" width="100%" style="margin:0 auto 16px;">
        <tr>
          <td align="center" style="padding:4px 0;">
            <a href="{course_url}" target="_blank" class="cta-button" style="display:inline-block;background:linear-gradient(135deg,#D97706 0%,#B45309 100%);color:#ffffff;font-size:15px;font-weight:700;padding:15px 36px;border-radius:9999px;text-decoration:none;text-align:center;box-shadow:0 6px 18px rgba(217,119,6,0.35);margin:4px 6px;">
              🚀 Start Learning Course Now
            </a>
            <a href="{invoice_url}" target="_blank" style="display:inline-block;background:#F1F5F9;color:#334155;font-size:13px;font-weight:700;padding:14px 24px;border-radius:9999px;text-decoration:none;text-align:center;border:1px solid #CBD5E1;margin:4px 6px;">
              🧾 View &amp; Print Official Invoice
            </a>
          </td>
        </tr>
      </table>

      <div style="text-align:center;font-size:12px;color:#64748B;line-height:1.6;margin-top:20px;">
        This is a computer-generated tax invoice &amp; enrollment bill issued under the Central Goods &amp; Services Tax Act, 2017.<br>
        For curriculum queries or support, email <a href="mailto:support@divinlink.com" style="color:#B45309;font-weight:600;">support@divinlink.com</a> or WhatsApp +91 91530 08182.
      </div>
    """

    return render_email(
        title=f"Tax Invoice & Enrollment Receipt — {course_title}",
        content_html=content,
        preheader=f"Your official invoice #{invoice_number} and access for {course_title} are confirmed.",
        headline=headline,
        lead_text=lead_text,
    )


def shop_order_invoice_email_html(
    user_name: str,
    user_email: str,
    order_number: str,
    invoice_number: str,
    payment_id: str,
    amount_inr: float,
    payment_method: str = "Online / Razorpay",
    purchase_date: str = "",
    items: list[dict] | None = None,
    free_gifts: list[dict] | None = None,
    subtotal: float = 0.0,
    discount_amount: float = 0.0,
    coupon_code: str | None = None,
    shipping_fee: float = 0.0,
    tax_amount: float = 0.0,
    is_tax_invoice: bool = False,
    shipping_address: dict | None = None,
    sankalpa: dict | None = None,
    cashback_coins: int = 0,
    order_url: str = "",
    invoice_url: str = "",
    support_phone: str = "+91 91530 08182",
    support_email: str = "support@divinlink.com",
) -> str:
    """Official, luxury Tax Invoice & Sacred Order Receipt email template for physical AstroStore purchases."""
    app_name = "DivinLink Sacred AstroStore"
    headline = "🧾 Tax Invoice & Order Receipt"
    formatted_amount = f"₹{amount_inr:,.2f}".replace(".00", "")

    lead_text = (
        f"Dear <strong>{user_name}</strong>, thank you for welcoming consecrated Vedic remedies into your sacred home. "
        f"Your payment of <strong>{formatted_amount}</strong> for Order <strong>#{order_number}</strong> has been "
        f"successfully verified and confirmed. Your holy items are now queued for auspicious Vedic consecration (Prana Pratishtha) in Varanasi."
    )

    frontend_base = getattr(settings, "FRONTEND_URL", "https://astra-astrology-web.vercel.app").rstrip("/")
    if not order_url:
        order_url = f"{frontend_base}/account/orders"
    if not invoice_url:
        invoice_url = f"{frontend_base}/account/orders"

    # Line item rows
    item_rows_html = ""
    for it in (items or []):
        t = it.get("title", "Consecrated Sacred Remedy")
        sku = it.get("sku", "SKU")
        cat = it.get("category_name", "Vedic Remedy")
        qty = it.get("quantity", 1)
        unit_p = f"₹{float(it.get('unit_sale_price', 0)):,.2f}".replace(".00", "")
        line_t = f"₹{float(it.get('line_total', 0)):,.2f}".replace(".00", "")
        gift_note = ""
        if it.get("free_gift_title"):
            gift_note = f"<div style='font-size:11px;color:#B45309;font-weight:600;margin-top:2px;'>🎁 Free Gift: {it['free_gift_title']}</div>"

        item_rows_html += f"""
        <tr>
          <td style="padding:10px 8px;border-bottom:1px solid #F1F5F9;vertical-align:top;">
            <div style="font-weight:700;color:#0F172A;font-size:13px;">{t}</div>
            <div style="font-size:11px;color:#64748B;font-family:monospace;margin-top:1px;">SKU: {sku} • {cat}</div>
            {gift_note}
          </td>
          <td style="padding:10px 8px;border-bottom:1px solid #F1F5F9;text-align:center;color:#334155;font-size:12px;vertical-align:top;font-weight:600;">
            {qty}
          </td>
          <td style="padding:10px 8px;border-bottom:1px solid #F1F5F9;text-align:right;color:#334155;font-size:12px;vertical-align:top;">
            {unit_p}
          </td>
          <td style="padding:10px 8px;border-bottom:1px solid #F1F5F9;text-align:right;font-weight:700;color:#0F172A;font-size:13px;vertical-align:top;">
            {line_t}
          </td>
        </tr>
        """

    # Free gifts rows
    for g in (free_gifts or []):
        g_title = g.get("title", "Complimentary Sacred Vedic Blessing Gift")
        item_rows_html += f"""
        <tr style="background:#FFFDF7;">
          <td style="padding:10px 8px;border-bottom:1px solid #F1F5F9;vertical-align:top;">
            <div style="font-weight:700;color:#B45309;font-size:12px;">🎁 {g_title}</div>
            <div style="font-size:10px;color:#64748B;">Complimentary Vedic Blessing with Order</div>
          </td>
          <td style="padding:10px 8px;border-bottom:1px solid #F1F5F9;text-align:center;color:#059669;font-size:12px;vertical-align:top;font-weight:700;">1</td>
          <td style="padding:10px 8px;border-bottom:1px solid #F1F5F9;text-align:right;color:#059669;font-size:12px;vertical-align:top;font-weight:600;">FREE</td>
          <td style="padding:10px 8px;border-bottom:1px solid #F1F5F9;text-align:right;font-weight:700;color:#059669;font-size:12px;vertical-align:top;">₹0</td>
        </tr>
        """

    # Address block
    addr_html = ""
    if shipping_address:
        recip = shipping_address.get("recipient_name") or user_name
        phone = shipping_address.get("phone_number") or ""
        a1 = shipping_address.get("address_line1") or ""
        a2 = shipping_address.get("address_line2") or ""
        city = shipping_address.get("city") or ""
        st = shipping_address.get("state") or ""
        pin = shipping_address.get("pincode") or ""
        addr_html = f"<strong>{recip}</strong> • {phone}<br>{a1}"
        if a2:
            addr_html += f", {a2}"
        addr_html += f"<br>{city}, {st} - {pin}, India"

    # Sankalpa block
    sankalpa_html = ""
    if sankalpa and (sankalpa.get("devotee_name") or sankalpa.get("gotra")):
        d_name = sankalpa.get("devotee_name") or user_name
        g_name = sankalpa.get("gotra") or "Kashyap"
        sankalpa_html = f"""
        <div style="margin-top:12px;padding:10px 14px;background:#FFFBEB;border:1px dashed #FDE68A;border-radius:10px;font-size:12px;color:#92400E;">
          🕉️ <strong>পবিত্র সংকল্প (Energization Sankalpa):</strong> Devotee: <strong>{d_name}</strong> • Gotra: <strong>{g_name}</strong>
        </div>
        """

    # Financial rows
    subtotal_str = f"₹{subtotal:,.2f}".replace(".00", "")
    discount_str = f"- ₹{discount_amount:,.2f}".replace(".00", "") if discount_amount > 0 else ""
    shipping_str = "FREE" if shipping_fee == 0 else f"₹{shipping_fee:,.2f}".replace(".00", "")
    tax_str = f"₹{tax_amount:,.2f}".replace(".00", "") if is_tax_invoice else "₹0 (Exempt / Bill of Supply)"

    content = f"""
      <!-- Official Invoice Card -->
      <table role="presentation" cellpadding="0" cellspacing="0" border="0" width="100%" style="margin:0 0 24px;background:#FFFFFF;border:2px solid #C89B3C;border-radius:18px;overflow:hidden;box-shadow:0 6px 24px rgba(200,155,60,0.15);">
        <!-- Top Golden Header Banner -->
        <tr>
          <td style="background:linear-gradient(135deg,#FFFDF7 0%,#FDF6E2 100%);padding:24px 20px;text-align:center;border-bottom:1px solid #E5D5A5;">
            <div style="font-size:30px;line-height:1;margin-bottom:6px;color:#8B6508;">ॐ</div>
            <div style="font-size:11px;font-weight:800;letter-spacing:2px;color:#8B6508;text-transform:uppercase;margin-bottom:4px;">
              DivinLink Sacred AstroStore • বিশ্ব প্রতিকার বিতান
            </div>
            <div style="font-size:17px;font-family:Georgia,serif;font-weight:700;color:#1F2937;">
              Official Tax Invoice &amp; Consecrated Order Bill
            </div>
          </td>
        </tr>

        <!-- Invoice & Payment Metadata Grid -->
        <tr>
          <td style="padding:22px 24px;">
            <table role="presentation" cellpadding="0" cellspacing="0" border="0" width="100%" style="font-size:13px;border-bottom:1px solid #F1F5F9;padding-bottom:16px;">
              <tr>
                <td style="padding:4px 0;color:#64748B;font-weight:600;width:40%;">Invoice Number:</td>
                <td style="padding:4px 0;color:#0F172A;font-family:monospace;font-weight:700;">#{invoice_number}</td>
              </tr>
              <tr>
                <td style="padding:4px 0;color:#64748B;font-weight:600;">Order Reference:</td>
                <td style="padding:4px 0;color:#0F172A;font-family:monospace;font-weight:700;">#{order_number}</td>
              </tr>
              <tr>
                <td style="padding:4px 0;color:#64748B;font-weight:600;">Date of Issuance:</td>
                <td style="padding:4px 0;color:#0F172A;">{purchase_date}</td>
              </tr>
              <tr>
                <td style="padding:4px 0;color:#64748B;font-weight:600;">Razorpay Payment ID:</td>
                <td style="padding:4px 0;color:#0F172A;font-family:monospace;font-weight:600;">{payment_id}</td>
              </tr>
              <tr>
                <td style="padding:4px 0;color:#64748B;font-weight:600;">Payment Mode:</td>
                <td style="padding:4px 0;color:#0F172A;font-weight:600;">{payment_method}</td>
              </tr>
              <tr>
                <td style="padding:4px 0;color:#64748B;font-weight:600;">Payment Status:</td>
                <td style="padding:4px 0;">
                  <span style="display:inline-block;padding:2px 8px;background:#ECFDF5;color:#059669;border-radius:9999px;font-size:11px;font-weight:700;border:1px solid #A7F3D0;">
                    ✓ PAID &amp; CAPTURED
                  </span>
                </td>
              </tr>
            </table>

            <!-- Shipping Address Block -->
            {f'''
            <div style="margin:16px 0;padding:14px;background:#F8FAFC;border:1px solid #E2E8F0;border-radius:12px;">
              <div style="font-size:11px;font-weight:800;color:#64748B;letter-spacing:1px;text-transform:uppercase;margin-bottom:4px;">
                DELIVERY / SHIPPING ADDRESS
              </div>
              <div style="font-size:12px;color:#334155;line-height:1.5;">
                {addr_html}
              </div>
              {sankalpa_html}
            </div>
            ''' if addr_html else ''}

            <!-- Ordered Line Items Table -->
            <div style="margin:18px 0;">
              <div style="font-size:11px;font-weight:800;color:#8B6508;letter-spacing:1px;text-transform:uppercase;margin-bottom:8px;">
                ORDERED REMEDIES &amp; ITEMS
              </div>
              <table role="presentation" cellpadding="0" cellspacing="0" border="0" width="100%" style="font-size:12px;border-collapse:collapse;">
                <thead>
                  <tr style="background:#F1F5F9;color:#475569;font-size:11px;text-transform:uppercase;font-weight:700;">
                    <th align="left" style="padding:8px;border-bottom:2px solid #CBD5E1;">Item Details</th>
                    <th align="center" style="padding:8px;border-bottom:2px solid #CBD5E1;width:12%;">Qty</th>
                    <th align="right" style="padding:8px;border-bottom:2px solid #CBD5E1;width:20%;">Price</th>
                    <th align="right" style="padding:8px;border-bottom:2px solid #CBD5E1;width:20%;">Total</th>
                  </tr>
                </thead>
                <tbody>
                  {item_rows_html}
                </tbody>
              </table>
            </div>

            <!-- Financial Calculation Table -->
            <table role="presentation" cellpadding="0" cellspacing="0" border="0" width="100%" style="margin-top:10px;font-size:12px;color:#475569;">
              <tr>
                <td style="padding:4px 0;">Subtotal:</td>
                <td style="padding:4px 0;text-align:right;font-weight:600;color:#0F172A;">{subtotal_str}</td>
              </tr>
              {f'''
              <tr>
                <td style="padding:4px 0;color:#059669;">Coupon Discount ({coupon_code or 'PROMO'}):</td>
                <td style="padding:4px 0;text-align:right;font-weight:600;color:#059669;">{discount_str}</td>
              </tr>
              ''' if discount_str else ''}
              <tr>
                <td style="padding:4px 0;">Sacred Packing &amp; Doorstep Delivery:</td>
                <td style="padding:4px 0;text-align:right;font-weight:600;color:#0F172A;">{shipping_str}</td>
              </tr>
              <tr>
                <td style="padding:4px 0;">Taxes / GST:</td>
                <td style="padding:4px 0;text-align:right;font-weight:600;color:#0F172A;">{tax_str}</td>
              </tr>
              <tr style="border-top:2px solid #E2E8F0;">
                <td style="padding:10px 0;font-size:14px;font-weight:700;color:#0F172A;">Net Grand Total Paid:</td>
                <td style="padding:10px 0;font-size:18px;font-weight:800;color:#B45309;text-align:right;">{formatted_amount}</td>
              </tr>
            </table>

            <!-- 100% Cashback Reward Box -->
            {f'''
            <div style="margin-top:14px;padding:12px 14px;background:linear-gradient(135deg,#ECFDF5 0%,#D1FAE5 100%);border:1px solid #A7F3D0;border-radius:12px;font-size:12px;color:#065F46;display:flex;align-items:center;">
              🪙 <strong>100% Cashback Benefit:</strong> {cashback_coins} Astra Coins reserved for your DivinLink Wallet upon doorstep delivery.
            </div>
            ''' if cashback_coins > 0 else ''}
          </td>
        </tr>
      </table>

      <!-- Two Action Buttons (CTA) -->
      <table role="presentation" cellpadding="0" cellspacing="0" border="0" width="100%" style="margin:0 auto 16px;">
        <tr>
          <td align="center" style="padding:4px 0;">
            <a href="{invoice_url}" target="_blank" style="display:inline-block;background:linear-gradient(135deg,#D97706 0%,#B45309 100%);color:#ffffff;font-size:14px;font-weight:700;padding:14px 32px;border-radius:9999px;text-decoration:none;text-align:center;box-shadow:0 6px 18px rgba(217,119,6,0.35);margin:4px 6px;">
              🧾 View &amp; Print Official Tax Invoice
            </a>
            <a href="{order_url}" target="_blank" style="display:inline-block;background:#F1F5F9;color:#334155;font-size:13px;font-weight:700;padding:14px 24px;border-radius:9999px;text-decoration:none;text-align:center;border:1px solid #CBD5E1;margin:4px 6px;">
              📦 Track My Order
            </a>
          </td>
        </tr>
      </table>

      <div style="text-align:center;font-size:12px;color:#64748B;line-height:1.6;margin-top:20px;">
        This is a computer-generated tax invoice &amp; sacred bill of supply issued under the Central Goods &amp; Services Tax Act, 2017.<br>
        For courier tracking queries or assistance, email <a href="mailto:{support_email}" style="color:#B45309;font-weight:600;">{support_email}</a> or WhatsApp {support_phone}.
      </div>
    """

    return render_email(
        title=f"Tax Invoice & Order Receipt — #{order_number}",
        content_html=content,
        preheader=f"Your official tax invoice #{invoice_number} for Order #{order_number} is confirmed.",
        headline=headline,
        lead_text=lead_text,
    )






