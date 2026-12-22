/*****************************************************************************
 *
 * foam_human.h: Human-editable structural FOAM syntax adapter.
 *
 * This file is part of Aldor.
 *
 * Aldor is licensed under the Apache License, Version 2.0.
 *
 * See legal/LICENSE in the Aldor distribution for details.
 *
 * Copyright (C) 2026 Stephen M. Watt.
 */

/*
 * Human-editable FOAM syntax, preliminary Build 37 implementation.
 *
 * Converts the structural human notation to legacy FOAM S-expression text.
 * The existing FOAM reader remains authoritative for node construction.
 */
#ifndef ALDOR_FOAM_HUMAN_H
#define ALDOR_FOAM_HUMAN_H

#include <string>

std::string foamHumanToSExpr(const std::string &source);

#endif
