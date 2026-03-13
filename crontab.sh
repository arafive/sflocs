#!/bin/bash

export LD_LIBRARY_PATH=/home/cfmi.arpal.org/meteo/instantclient_23_8:$LD_LIBRARY_PATH

# Sovrascrive ogni volta
echo "==== RUN: $(date) ====" > /home/cfmi.arpal.org/meteo/Nuovi_sflocs/plot.log
/home/cfmi.arpal.org/meteo/meteopy/bin/python /home/cfmi.arpal.org/meteo/Nuovi_sflocs/plot.py >> /home/cfmi.arpal.org/meteo/Nuovi_sflocs/plot.log 2>&1
