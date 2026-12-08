
import { useState } from "react";
import { Link } from "react-router-dom";
import {
  ScanFace,
  ShieldCheck,
  Zap,
  BrainCircuit,
  Camera,
  ArrowRight,
  Menu,
  X,
  Fingerprint,
  LockKeyhole,
  Sparkles,
  CheckCircle2,
  UserRound,
  Github,
  Linkedin,
  Mail,
  ChevronRight,
} from "lucide-react";

const navLinks = [
  ["Home", "#home"],
  ["About", "#about"],
  ["Features", "#features"],
  ["How It Works", "#how-it-works"],
  ["Demo", "#demo"],
  ["Contact", "#contact"],
];

const features = [
  {
    icon: ScanFace,
    title: "Face Enrollment",
    description: "Securely enroll your own facial profile with your permission.",
    number: "01",
  },
  {
    icon: ShieldCheck,
    title: "Secure Verification",
    description: "Verify your identity against your previously enrolled profile.",
    number: "02",
  },
  {
    icon: Zap,
    title: "Real-Time Processing",
    description: "Experience a smooth and responsive verification workflow.",
    number: "03",
  },
  {
    icon: BrainCircuit,
    title: "AI Technology",
    description: "Explore computer vision and modern machine learning.",
    number: "04",
  },
];

const steps = [
  {
    number: "01",
    icon: UserRound,
    title: "Create Account",
    description: "Create your personal FaceAI account.",
  },
  {
    number: "02",
    icon: Camera,
    title: "Enroll Your Face",
    description: "Enroll your own face after providing consent.",
  },
  {
    number: "03",
    icon: Fingerprint,
    title: "Verify Identity",
    description: "Compare a new capture with your enrolled profile.",
  },
];

function Logo() {
  return (
    <Link to="/" className="flex items-center gap-3 shrink-0">
      <div className="relative w-11 h-11 rounded-xl bg-gradient-to-br from-cyan-400/20 to-blue-600/20 border border-cyan-400/60 flex items-center justify-center shadow-[0_0_20px_rgba(0,217,255,0.15)]">
        <ScanFace size={29} className="text-cyan-300" />
      </div>
      <span className="text-2xl font-extrabold tracking-tight">
        Face<span className="text-cyan-400">AI</span>
      </span>
    </Link>
  );
}

function Eyebrow({ children }) {
  return (
    <div className="flex items-center gap-2 text-cyan-300 text-xs md:text-sm font-bold tracking-[0.2em] uppercase">
      <Sparkles size={15} />
      {children}
    </div>
  );
}

function Home() {
  const [menuOpen, setMenuOpen] = useState(false);

  return (
    <main className="min-h-screen overflow-hidden bg-[#030817] text-white">

      {/* BACKGROUND DECORATION */}
      <div className="fixed inset-0 pointer-events-none overflow-hidden">
        <div className="absolute -top-60 left-1/3 w-[600px] h-[600px] rounded-full bg-blue-600/10 blur-[150px]" />
        <div className="absolute top-[45%] -right-60 w-[600px] h-[600px] rounded-full bg-violet-600/10 blur-[150px]" />
      </div>

      {/* NAVIGATION */}
      <header className="sticky top-0 z-50 border-b border-white/[0.08] bg-[#030817]/85 backdrop-blur-2xl">
        <nav className="relative max-w-[1400px] mx-auto px-6 lg:px-12 h-[82px] flex items-center justify-between">

          <Logo />

          <div className="hidden lg:flex items-center gap-7">
            {navLinks.map(([label, href], index) => (
              <a
                key={label}
                href={href}
                className={`text-sm font-medium transition-colors hover:text-cyan-300 ${
                  index === 0 ? "text-cyan-300" : "text-slate-300"
                }`}
              >
                {label}
              </a>
            ))}
          </div>

          <div className="hidden lg:block">
            <Link
              to="/register"
              className="group flex items-center gap-2 rounded-full bg-gradient-to-r from-cyan-500 to-blue-600 px-6 py-3 text-sm font-bold shadow-[0_0_25px_rgba(0,140,255,0.25)] hover:shadow-[0_0_35px_rgba(0,200,255,0.4)] transition"
            >
              Get Started
              <ArrowRight size={16} className="group-hover:translate-x-1 transition" />
            </Link>
          </div>

          <button
            onClick={() => setMenuOpen(!menuOpen)}
            className="lg:hidden text-white p-2"
            aria-label="Toggle navigation"
          >
            {menuOpen ? <X size={25} /> : <Menu size={25} />}
          </button>

          {menuOpen && (
            <div className="absolute top-[81px] left-0 right-0 bg-[#071329] border-b border-cyan-400/20 p-6 flex flex-col gap-5 lg:hidden">
              {navLinks.map(([label, href]) => (
                <a
                  key={label}
                  href={href}
                  onClick={() => setMenuOpen(false)}
                  className="text-slate-200 hover:text-cyan-300"
                >
                  {label}
                </a>
              ))}
              <Link
                to="/register"
                className="rounded-full bg-blue-600 px-5 py-3 text-center font-bold"
              >
                Get Started →
              </Link>
            </div>
          )}
        </nav>
      </header>

      {/* HERO */}
      <section id="home" className="relative max-w-[1400px] mx-auto px-6 lg:px-12 pt-20 pb-24 lg:pt-28 lg:pb-32">
        <div className="grid lg:grid-cols-[1.05fr_0.95fr] items-center gap-14">

          <div className="relative z-10">
            <Eyebrow>Next Generation AI Experience</Eyebrow>

            <h1 className="mt-7 text-6xl md:text-8xl font-black tracking-[-0.06em] leading-[1.05]">
              Face
              <span className="bg-gradient-to-r from-cyan-300 via-blue-400 to-violet-500 bg-clip-text text-transparent">
                AI
              </span>
              <span className="block text-3xl md:text-4xl tracking-tight font-bold text-white mt-5">
                Face Recognition System
              </span>
            </h1>

            <p className="mt-7 text-xl md:text-2xl font-semibold text-cyan-300">
              Identify. Verify. Secure.
            </p>

            <p className="mt-5 max-w-xl text-slate-400 text-base md:text-lg leading-8">
              Experience AI-powered personal identity verification.
              Enroll your own face and explore intelligent technology
              built around privacy, security and user control.
            </p>

            <div className="flex flex-wrap gap-4 mt-9">
              <Link
                to="/register"
                className="group flex items-center gap-3 rounded-xl bg-gradient-to-r from-cyan-500 to-blue-600 px-7 py-4 font-bold shadow-[0_0_30px_rgba(0,160,255,0.25)] hover:-translate-y-1 transition"
              >
                Explore FaceAI
                <ArrowRight size={18} className="group-hover:translate-x-1 transition" />
              </Link>

              <a
                href="#about"
                className="flex items-center gap-2 rounded-xl border border-white/15 bg-white/[0.04] px-7 py-4 font-semibold hover:border-cyan-400/50 transition"
              >
                Discover More
                <ChevronRight size={17} />
              </a>
            </div>

            <div className="flex flex-wrap gap-7 mt-10 text-sm text-slate-400">
              <span className="flex items-center gap-2">
                <ShieldCheck size={17} className="text-cyan-400" />
                Privacy First
              </span>
              <span className="flex items-center gap-2">
                <BrainCircuit size={17} className="text-cyan-400" />
                AI Powered
              </span>
              <span className="flex items-center gap-2">
                <LockKeyhole size={17} className="text-cyan-400" />
                User Control
              </span>
            </div>
          </div>

          {/* HERO PORTRAIT */}
          <div className="relative flex items-center justify-center min-h-[420px]">

            <div className="absolute w-[400px] h-[400px] md:w-[500px] md:h-[500px] rounded-full border border-cyan-400/15" />
            <div className="absolute w-[330px] h-[330px] md:w-[420px] md:h-[420px] rounded-full border border-blue-400/20 border-dashed animate-[spin_40s_linear_infinite]" />

            <div className="absolute w-[280px] h-[280px] md:w-[350px] md:h-[350px] rounded-full bg-blue-500/20 blur-[90px]" />

            <div className="relative w-[270px] h-[350px] md:w-[340px] md:h-[440px]">
              <img
                src="https://images.unsplash.com/photo-1500648767791-00dcc994a43e?w=900&auto=format&fit=crop&q=90"
                alt="Illustrative portrait representing FaceAI"
                className="w-full h-full object-cover rounded-[48%_48%_18%_18%] border border-cyan-300/60 shadow-[0_0_65px_rgba(0,160,255,0.22)]"
              />

              <div className="absolute inset-0 rounded-[48%_48%_18%_18%] bg-gradient-to-t from-blue-950/60 via-transparent to-transparent" />

              <div className="absolute inset-0 rounded-[48%_48%_18%_18%] border-2 border-cyan-300/40" />

              <div className="absolute top-0 left-0 w-16 h-16 border-t-[3px] border-l-[3px] border-cyan-300 rounded-tl-3xl" />
              <div className="absolute top-0 right-0 w-16 h-16 border-t-[3px] border-r-[3px] border-cyan-300 rounded-tr-3xl" />
              <div className="absolute bottom-0 left-0 w-16 h-16 border-b-[3px] border-l-[3px] border-cyan-300 rounded-bl-3xl" />
              <div className="absolute bottom-0 right-0 w-16 h-16 border-b-[3px] border-r-[3px] border-cyan-300 rounded-br-3xl" />
            </div>

            <div className="absolute bottom-10 right-0 md:right-[-5px] rounded-2xl border border-cyan-400/40 bg-[#07172d]/95 backdrop-blur-xl p-4 shadow-xl">
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 rounded-xl bg-emerald-400/10 flex items-center justify-center">
                  <ShieldCheck className="text-emerald-400" size={24} />
                </div>
                <div>
                  <p className="text-sm font-bold">FaceAI Platform</p>
                  <p className="text-xs text-cyan-300 mt-1">Personal Verification</p>
                </div>
              </div>
            </div>

            <div className="absolute top-10 left-0 md:left-[-10px] rounded-xl border border-blue-400/30 bg-[#07172d]/90 backdrop-blur-xl px-4 py-3">
              <p className="text-xs text-slate-400">AI TECHNOLOGY</p>
              <p className="text-sm font-bold text-cyan-300 mt-1">Intelligent Vision</p>
            </div>
          </div>
        </div>
      </section>

      {/* FEATURES */}
      <section id="features" className="relative border-y border-white/[0.07] bg-[#071329]">
        <div className="max-w-[1400px] mx-auto px-6 lg:px-12 py-24">

          <div className="flex flex-col md:flex-row md:items-end justify-between gap-6 mb-12">
            <div>
              <Eyebrow>Platform Capabilities</Eyebrow>
              <h2 className="text-3xl md:text-5xl font-extrabold mt-4">
                Technology That
                <span className="text-cyan-400"> Inspires.</span>
              </h2>
            </div>
            <p className="max-w-md text-slate-400 leading-7">
              Explore the capabilities behind our personal face
              enrollment and verification experience.
            </p>
          </div>

          <div className="grid sm:grid-cols-2 xl:grid-cols-4 gap-5">
            {features.map((feature) => {
              const Icon = feature.icon;

              return (
                <div
                  key={feature.number}
                  className="group relative overflow-hidden rounded-2xl border border-white/10 bg-gradient-to-br from-[#102343] to-[#071329] p-7 hover:border-cyan-400/50 hover:-translate-y-2 transition duration-300"
                >
                  <span className="absolute top-5 right-6 text-xs text-slate-600 font-bold">
                    {feature.number}
                  </span>

                  <div className="w-14 h-14 rounded-2xl bg-cyan-400/10 border border-cyan-400/20 flex items-center justify-center group-hover:bg-cyan-400/20 transition">
                    <Icon size={28} className="text-cyan-300" />
                  </div>

                  <h3 className="text-lg font-bold mt-7">
                    {feature.title}
                  </h3>

                  <p className="text-sm text-slate-400 leading-7 mt-3">
                    {feature.description}
                  </p>

                  <div className="absolute bottom-0 left-0 w-full h-[2px] bg-gradient-to-r from-transparent via-cyan-400 to-transparent opacity-0 group-hover:opacity-100 transition" />
                </div>
              );
            })}
          </div>
        </div>
      </section>

      {/* ABOUT */}
      <section id="about" className="max-w-[1400px] mx-auto px-6 lg:px-12 py-24">
        <div className="grid lg:grid-cols-2 gap-16 items-center">

          <div className="relative rounded-3xl border border-blue-400/20 bg-gradient-to-br from-[#10264a] to-[#080e26] p-10 md:p-14 overflow-hidden">
            <div className="absolute -right-20 -top-20 w-72 h-72 bg-blue-500/20 rounded-full blur-[90px]" />

            <div className="relative">
              <div className="w-20 h-20 rounded-2xl border border-cyan-400/40 bg-cyan-400/10 flex items-center justify-center">
                <ScanFace size={48} className="text-cyan-300" />
              </div>

              <h3 className="text-3xl font-bold mt-8">
                Intelligence Meets
                <span className="block text-cyan-300 mt-2">Personal Security.</span>
              </h3>

              <p className="text-slate-400 leading-7 mt-5">
                A technology learning experience exploring
                responsible AI and personal identity verification.
              </p>

              <div className="grid grid-cols-2 gap-4 mt-9">
                <div className="rounded-xl bg-white/[0.04] p-4 border border-white/10">
                  <Fingerprint className="text-cyan-400" size={25} />
                  <p className="font-semibold mt-3">Computer Vision</p>
                </div>
                <div className="rounded-xl bg-white/[0.04] p-4 border border-white/10">
                  <BrainCircuit className="text-violet-400" size={25} />
                  <p className="font-semibold mt-3">Artificial Intelligence</p>
                </div>
              </div>
            </div>
          </div>

          <div>
            <Eyebrow>Discover FaceAI</Eyebrow>

            <h2 className="text-4xl md:text-5xl font-extrabold leading-tight mt-5">
              A Smarter Approach to
              <span className="text-cyan-400"> Personal Verification.</span>
            </h2>

            <p className="text-slate-400 leading-8 mt-7">
              FaceAI is a modern learning project focused on
              personal face enrollment and identity verification.
              It combines a professional web experience with
              computer vision concepts and responsible AI practices.
            </p>

            <div className="space-y-5 mt-8">
              {[
                "Consent-based face enrollment",
                "Personal identity verification",
                "User-controlled biometric information",
                "Privacy-conscious design",
              ].map((item) => (
                <div key={item} className="flex items-center gap-3">
                  <CheckCircle2 size={20} className="text-cyan-400 shrink-0" />
                  <span className="text-slate-200">{item}</span>
                </div>
              ))}
            </div>
          </div>
        </div>
      </section>

      {/* HOW IT WORKS */}
      <section id="how-it-works" className="bg-[#071329] border-y border-white/[0.07]">
        <div className="max-w-[1400px] mx-auto px-6 lg:px-12 py-24">

          <div className="text-center mb-16">
            <Eyebrow>Simple Three-Step Process</Eyebrow>
            <h2 className="text-3xl md:text-5xl font-extrabold mt-5">
              How FaceAI Works
            </h2>
            <p className="text-slate-400 mt-5">
              A simple personal verification journey.
            </p>
          </div>

          <div className="grid md:grid-cols-3 gap-6">
            {steps.map((step) => {
              const Icon = step.icon;

              return (
                <div key={step.number} className="relative rounded-2xl border border-white/10 bg-[#0b1d39] p-8 text-center hover:border-cyan-400/50 transition">
                  <span className="text-xs tracking-[0.2em] text-cyan-400 font-bold">
                    STEP {step.number}
                  </span>

                  <div className="mx-auto mt-6 w-16 h-16 rounded-2xl bg-cyan-400/10 border border-cyan-400/20 flex items-center justify-center">
                    <Icon size={30} className="text-cyan-300" />
                  </div>

                  <h3 className="text-xl font-bold mt-6">{step.title}</h3>
                  <p className="text-sm text-slate-400 mt-3 leading-7">
                    {step.description}
                  </p>
                </div>
              );
            })}
          </div>
        </div>
      </section>

      {/* DEMO */}
      <section id="demo" className="max-w-[1400px] mx-auto px-6 lg:px-12 py-24">
        <div className="relative overflow-hidden rounded-3xl border border-cyan-400/30 bg-gradient-to-br from-[#10264b] via-[#0b1736] to-[#17103c] p-9 md:p-16 text-center">

          <div className="absolute -top-40 left-1/2 -translate-x-1/2 w-96 h-96 bg-cyan-500/15 blur-[100px] rounded-full" />

          <div className="relative">
            <div className="mx-auto w-16 h-16 rounded-2xl bg-cyan-400/10 border border-cyan-400/30 flex items-center justify-center">
              <Camera size={32} className="text-cyan-300" />
            </div>

            <Eyebrow>Explore The Experience</Eyebrow>

            <h2 className="text-3xl md:text-5xl font-extrabold mt-5">
              Ready to Explore FaceAI?
            </h2>

            <p className="max-w-2xl mx-auto text-slate-400 leading-7 mt-5">
              Create your account to explore personal face
              enrollment and verification features.
            </p>

            <div className="flex flex-wrap justify-center gap-4 mt-9">
              <Link
                to="/register"
                className="flex items-center gap-2 rounded-xl bg-gradient-to-r from-cyan-500 to-blue-600 px-8 py-4 font-bold hover:-translate-y-1 transition"
              >
                Start Enrollment
                <ArrowRight size={18} />
              </Link>

              <Link
                to="/login"
                className="rounded-xl border border-white/20 px-8 py-4 font-bold hover:border-cyan-400 transition"
              >
                Sign In
              </Link>
            </div>

            <p className="text-xs text-slate-500 mt-6">
              Only use your own face or a person's face with their explicit permission.
            </p>
          </div>
        </div>
      </section>

      {/* CONTACT */}
      <section id="contact" className="bg-[#071329] border-t border-white/[0.07]">
        <div className="max-w-[1400px] mx-auto px-6 lg:px-12 py-20 text-center">

          <Eyebrow>Let's Connect</Eyebrow>

          <h2 className="text-3xl md:text-5xl font-extrabold mt-5">
            Contact <span className="text-cyan-400">FaceAI</span>
          </h2>

          <p className="max-w-xl mx-auto text-slate-400 mt-5 leading-7">
            Interested in learning more about the FaceAI project?
            Get in touch with us.
          </p>

          <a
            href="mailto:contact@faceai.example"
            className="inline-flex items-center gap-3 mt-8 rounded-xl border border-cyan-400/40 bg-cyan-400/10 px-7 py-4 text-cyan-300 font-bold hover:bg-cyan-400/20 transition"
          >
            <Mail size={19} />
            Contact Us
            <ArrowRight size={17} />
          </a>
        </div>
      </section>

      {/* FOOTER */}
      <footer className="bg-[#020612] border-t border-white/[0.08]">
        <div className="max-w-[1400px] mx-auto px-6 lg:px-12 py-10">

          <div className="flex flex-col md:flex-row items-center justify-between gap-8">

            <div>
              <Logo />
              <p className="text-sm text-slate-500 mt-3">
                Identify • Verify • Secure
              </p>
            </div>

            <div className="flex flex-wrap justify-center gap-6 text-sm text-slate-400">
              {navLinks.map(([label, href]) => (
                <a key={label} href={href} className="hover:text-cyan-300 transition">
                  {label}
                </a>
              ))}
            </div>

            <div className="flex gap-4 text-slate-400">
              <a href="https://github.com" aria-label="GitHub" className="hover:text-cyan-300"><Github /></a>
              <a href="https://linkedin.com" aria-label="LinkedIn" className="hover:text-cyan-300"><Linkedin /></a>
              <a href="mailto:contact@faceai.example" aria-label="Email" className="hover:text-cyan-300"><Mail /></a>
            </div>
          </div>

          <div className="border-t border-white/[0.07] mt-8 pt-6 text-center text-xs text-slate-600">
            © 2026 FaceAI. All rights reserved.
          </div>
        </div>
      </footer>

    </main>
  );
}

export default Home;
