"use client";

import React from "react";
import Link from "next/link";
import { MotionConfig, motion, useReducedMotion } from "framer-motion";
import {
  AudioLines,
  CheckCircle2,
  ChevronDown,
  ChevronRight,
  Headphones,
  Smartphone,
} from "lucide-react";

const STEPS = [
  {
    number: "01",
    title: "Call GovZa",
    description: "Dial the GovZa Voice number from your phone.",
    duration: 0.5,
    iconType: "phone" as const,
    accent: "emerald",
  },
  {
    number: "02",
    title: "Speak Naturally",
    description: "Ask your question or request the service.",
    duration: 0.65,
    iconType: "wave" as const,
    accent: "teal",
  },
  {
    number: "03",
    title: "Get Instant Help",
    description: "Receive accurate guidance or assistance.",
    duration: 0.8,
    iconType: "headset" as const,
    accent: "orange",
  },
  {
    number: "04",
    title: "Access Services",
    description: "Follow the next steps to complete your request.",
    duration: 0.95,
    iconType: "check" as const,
    accent: "emerald",
  },
];

function StepGlowingIcon({
  iconType,
  accent,
  shouldReduceMotion,
}: {
  iconType: "phone" | "wave" | "headset" | "check";
  accent: string;
  shouldReduceMotion: boolean | null;
}) {
  const isOrange = accent === "orange";
  const ringCls = isOrange
    ? "border-orange-400/45 from-orange-400/20 to-navy-950/90 text-orange-300 shadow-[0_0_22px_rgba(249,115,22,0.3)]"
    : "border-emerald-400/40 from-emerald-400/25 to-emerald-950/80 text-emerald-300 shadow-[0_0_24px_rgba(16,185,129,0.35)]";
  const discCls = isOrange
    ? "border-orange-400/40 bg-orange-500/20"
    : "border-emerald-400/40 bg-emerald-500/20";
  const iconColor = isOrange ? "text-orange-300" : "text-emerald-300";

  return (
    <motion.div
      initial={shouldReduceMotion ? false : { scale: 0.9, opacity: 0.7 }}
      whileInView={{ scale: 1, opacity: 1 }}
      whileHover={shouldReduceMotion ? undefined : { scale: 1.08 }}
      viewport={{ once: true, amount: "some" }}
      transition={{ duration: 0.4, ease: "easeOut" }}
      className="relative flex h-24 w-full flex-col items-center justify-center will-change-transform"
    >
      {/* Lightweight radial disc glow (no costly filter blur) */}
      <div
        className={`absolute bottom-2 h-3 w-20 rounded-full border ${discCls}`}
        aria-hidden="true"
      />

      <div
        className={`relative z-10 flex h-14 w-14 items-center justify-center rounded-2xl border bg-gradient-to-b ${ringCls}`}
      >
        {iconType === "phone" && <Smartphone className={`h-7 w-7 ${iconColor}`} />}
        {iconType === "wave" && <AudioLines className={`h-7 w-7 ${iconColor}`} />}
        {iconType === "headset" && <Headphones className={`h-7 w-7 ${iconColor}`} />}
        {iconType === "check" && <CheckCircle2 className={`h-7 w-7 ${iconColor}`} />}
      </div>
    </motion.div>
  );
}

export function HowItWorksSection() {
  const shouldReduceMotion = useReducedMotion();

  const containerVariants = {
    hidden: {},
    visible: {
      transition: {
        staggerChildren: shouldReduceMotion ? 0 : 0.15,
      },
    },
  };

  return (
    <MotionConfig reducedMotion="user">
      <section
        className="relative overflow-hidden bg-[#030b09] py-20 text-white"
        style={{
          backgroundImage:
            "radial-gradient(ellipse 60% 40% at 50% 0%, rgba(16,185,129,0.14), transparent 70%), radial-gradient(ellipse 50% 30% at 85% 95%, rgba(249,115,22,0.08), transparent 70%)",
        }}
      >
        <div className="relative mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
          {/* Heading (700ms fade in + move up) */}
          <motion.div
            initial={shouldReduceMotion ? false : { opacity: 0, y: 20 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true, amount: "some" }}
            transition={{ duration: 0.7, ease: "easeOut" }}
            className="mx-auto max-w-2xl text-center will-change-transform"
          >
            <div className="inline-flex items-center gap-2 rounded-full border border-emerald-500/35 bg-[#061813] px-3.5 py-1 text-xs font-semibold text-emerald-300">
              <AudioLines className="h-3.5 w-3.5 text-emerald-400" />
              How It Works
            </div>
            <h2 className="mt-4 text-3xl font-extrabold tracking-tight text-white sm:text-4xl">
              How <span className="text-emerald-400">GovZa Voice</span> works
            </h2>
            <p className="mt-3 text-sm text-slate-300 sm:text-base">
              Get government services in just a few simple steps.
            </p>
            <div className="mx-auto mt-4 h-0.5 w-16 rounded-full bg-gradient-to-r from-emerald-400 via-emerald-300 to-orange-400" />
          </motion.div>

          {/* 4 Visually Connected Steps */}
          <motion.div
            variants={containerVariants}
            initial={shouldReduceMotion ? false : "hidden"}
            whileInView="visible"
            viewport={{ once: true, amount: "some" }}
            className="relative mt-14"
          >
            {/* Mobile vertical timeline line */}
            <motion.div
              initial={shouldReduceMotion ? false : { scaleY: 0 }}
              whileInView={{ scaleY: 1 }}
              viewport={{ once: true, amount: "some" }}
              transition={{ duration: 1.2, ease: "easeOut" }}
              style={{ transformOrigin: "top" }}
              className="absolute bottom-8 left-6 top-8 w-0.5 bg-gradient-to-b from-emerald-400 via-orange-400/60 to-emerald-400/20 lg:hidden"
              aria-hidden="true"
            />

            <div className="grid gap-6 pl-12 lg:grid-cols-4 lg:gap-8 lg:pl-0">
              {STEPS.map((step, idx) => (
                <div key={step.number} className="relative flex flex-col">
                  {/* Mobile timeline node */}
                  <span
                    className="absolute -left-9 top-8 flex h-6 w-6 items-center justify-center rounded-full border border-emerald-400 bg-[#04140f] text-[10px] font-bold text-emerald-300 lg:hidden"
                    aria-hidden="true"
                  >
                    {idx + 1}
                  </span>

                  {/* Desktop progressive connecting line + circular chevron to next step */}
                  {idx < STEPS.length - 1 && (
                    <div
                      className="pointer-events-none absolute -right-7 top-1/2 z-20 hidden w-6 -translate-y-1/2 items-center justify-center lg:flex"
                      aria-hidden="true"
                    >
                      <motion.div
                        initial={shouldReduceMotion ? false : { scaleX: 0 }}
                        whileInView={{ scaleX: 1 }}
                        viewport={{ once: true, amount: "some" }}
                        transition={{ duration: 1.2, ease: "easeOut", delay: 0.15 * idx }}
                        style={{ transformOrigin: "left" }}
                        className="absolute inset-x-0 h-[1.5px] bg-gradient-to-r from-emerald-500/60 to-emerald-400"
                      />
                      <span className="relative z-10 flex h-7 w-7 items-center justify-center rounded-full border border-emerald-400/50 bg-[#051611] text-emerald-300">
                        <ChevronRight className="h-4 w-4" />
                      </span>
                    </div>
                  )}

                  {/* Step Card */}
                  <motion.div
                    initial={shouldReduceMotion ? false : { opacity: 0, y: 26 }}
                    whileInView={{ opacity: 1, y: 0 }}
                    whileHover={shouldReduceMotion ? undefined : { y: -6 }}
                    viewport={{ once: true, amount: "some" }}
                    transition={{
                      duration: step.duration,
                      ease: "easeOut",
                      delay: shouldReduceMotion ? 0 : idx * 0.15,
                    }}
                    className={`group relative flex h-full flex-col items-center rounded-2xl border bg-gradient-to-b from-[#071a14] to-[#040e0b] p-6 text-center shadow-lg transition-colors will-change-transform ${
                      step.accent === "orange"
                        ? "border-orange-500/30 hover:border-orange-400/75"
                        : "border-emerald-500/25 hover:border-emerald-400/75"
                    }`}
                  >
                    {/* Step Badge */}
                    <span
                      className={`self-start rounded-full border px-2.5 py-0.5 text-xs font-bold ${
                        step.accent === "orange"
                          ? "border-orange-400/45 bg-orange-500/10 text-orange-300"
                          : "border-emerald-500/40 bg-[#051611] text-emerald-300"
                      }`}
                    >
                      {step.number}
                    </span>

                    {/* Glowing Icon */}
                    <div className="my-3 w-full">
                      <StepGlowingIcon
                        iconType={step.iconType}
                        accent={step.accent}
                        shouldReduceMotion={shouldReduceMotion}
                      />
                    </div>

                    <h3 className="mt-2 text-lg font-bold text-white">{step.title}</h3>
                    <p className="mt-2 text-xs leading-relaxed text-slate-300 sm:text-sm">
                      {step.description}
                    </p>
                  </motion.div>
                </div>
              ))}
            </div>
          </motion.div>

          {/* Bottom scroll cue -> How It Works page */}
          <div className="mt-12 flex flex-col items-center justify-center gap-2">
            <Link
              href="/how-it-works"
              className="group flex flex-col items-center gap-2 text-xs font-medium text-slate-400 transition hover:text-emerald-300"
            >
              <span className="flex h-8 w-5 items-center justify-center rounded-full border border-emerald-500/40 bg-[#061813] text-emerald-400 group-hover:border-emerald-400">
                <ChevronDown className="h-3.5 w-3.5" />
              </span>
              <span>Scroll to learn more</span>
            </Link>
          </div>
        </div>
      </section>
    </MotionConfig>
  );
}
