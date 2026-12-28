# 3Dii-U LAN Bridge for Luma3DS (Experimental)
# Requires devkitARM + libctru (dkp-pacman -S 3ds-dev)

ifeq ($(strip $(DEVKITARM)),)
$(error "Please set DEVKITARM in your environment (export DEVKITARM=<path to>/devkitARM)")
endif

include $(DEVKITARM)/3ds_rules

TARGET   := 3diiu_lan_bridge
BUILD    := build
SOURCES  := source
INCLUDES := include

ARCH     := -march=armv6k -mtune=mpcore -mfloat-abi=hard -mtp=soft
CFLAGS   := -O2 -Wall -Wextra -D_3DS -DARM11 $(ARCH) -Iinclude -I$(DEVKITPRO)/libctru/include
LDFLAGS  := -specs=3dsx.specs -g $(ARCH) -L$(DEVKITPRO)/libctru/lib
LIBS     := -lctru -lm

CFILES   := $(wildcard $(SOURCES)/*.c)
OFILES   := $(patsubst $(SOURCES)/%.c,$(BUILD)/%.o,$(CFILES))

all: $(BUILD)/$(TARGET).elf

$(BUILD):
	@mkdir -p $(BUILD)

$(BUILD)/%.o: $(SOURCES)/%.c | $(BUILD)
	$(CC) $(CFLAGS) -c $< -o $@

$(BUILD)/$(TARGET).elf: $(OFILES)
	$(CC) $(LDFLAGS) $(OFILES) $(LIBS) -o $@

clean:
	rm -rf $(BUILD)
