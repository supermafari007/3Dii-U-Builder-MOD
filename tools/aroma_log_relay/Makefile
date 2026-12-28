# 3Dii-U Log Relay — Aroma Plugin (.wps) Makefile
# Requires devkitPPC + wut + wups (C:/devkitPro) and toolchain/network_ppc
DEVKITPRO ?= /opt/devkitpro
DEVKITPPC ?= $(DEVKITPRO)/devkitPPC
WUT_ROOT  ?= $(DEVKITPRO)/wut
WUPS_ROOT ?= $(DEVKITPRO)/wups
NET_ROOT  ?= ../../toolchain/network_ppc

CXX      := $(DEVKITPPC)/bin/powerpc-eabi-g++
ELF2RPL  := $(WUT_ROOT)/bin/elf2rpl

CXXFLAGS := -std=c++20 -O2 -Wall -mcpu=750 -meabi -mhard-float -ffunction-sections -fdata-sections \
            -D__WIIU__ -D__WUT__ -DCURL_STATICLIB \
            -I$(WUPS_ROOT)/include -I$(WUT_ROOT)/include -I$(NET_ROOT)/include

LDFLAGS  := -specs=$(WUPS_ROOT)/share/wups.specs -Wl,--gc-sections \
            -L$(WUPS_ROOT)/lib -L$(WUT_ROOT)/lib -L$(NET_ROOT)/lib

LIBS     := -lwups -lcurl -lmbedtls -lmbedx509 -lmbedcrypto -lbrotlidec -lbrotlicommon -lz -lwut

all: 3DiiU_LogRelay.wps

3DiiU_LogRelay.elf: src/main.cpp
	$(CXX) $(CXXFLAGS) src/main.cpp $(LDFLAGS) $(LIBS) -o $@

3DiiU_LogRelay.wps: 3DiiU_LogRelay.elf
	$(ELF2RPL) $< $@

clean:
	rm -f 3DiiU_LogRelay.elf 3DiiU_LogRelay.wps
