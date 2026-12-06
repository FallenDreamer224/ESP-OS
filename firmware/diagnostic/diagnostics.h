#pragma once
#include <Arduino.h>
void result(unsigned id, const char *event, bool ok, const char *detail = "");
void memory(unsigned id, const char *stage);
void dispatch(unsigned id, const char *command, const char *argument);
void cpuTest(unsigned id);
void storageBoot();
void storageTest(unsigned id, const char *token);
void storageRead(unsigned id);
void partitions(unsigned id);
void radioTest(unsigned id, const char *command);
void radioStop(unsigned id);
